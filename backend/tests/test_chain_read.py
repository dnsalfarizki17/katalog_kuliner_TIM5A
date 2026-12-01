from types import SimpleNamespace

import pytest
from web3.exceptions import ContractLogicError

from app.services import chain


class FakeWeb3:
    def __init__(self, *, code=b"\x60\x00", result=None, error=None):
        self.eth = SimpleNamespace(chain_id=31337, get_code=lambda _address: code)
        self.contract_args = None

        def contract(**kwargs):
            self.contract_args = kwargs

            def call():
                if error:
                    raise error
                return result

            return SimpleNamespace(
                functions=SimpleNamespace(
                    getWork=lambda _token_id: SimpleNamespace(call=call),
                ),
            )

        self.eth.contract = contract


def test_read_token_uses_recorded_address_and_chain(monkeypatch):
    address = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
    web = FakeWeb3(result=("FOOD-001", address, address, "ipfs://metadata"))
    monkeypatch.setattr(chain, "w3", lambda: web)
    monkeypatch.setattr(chain, "_abi", lambda: [])
    monkeypatch.setattr(chain, "_contract_address", lambda: pytest.fail("must use recorded asset address"))
    monkeypatch.setattr(chain, "get_settings", lambda: SimpleNamespace(chain_id=31337))

    result = chain.read_token(1, contract_address=address, expected_chain_id=31337)

    assert result["work_id"] == "FOOD-001"
    assert web.contract_args["address"] == address


def test_read_token_reports_contract_without_bytecode(monkeypatch):
    address = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
    web = FakeWeb3(code=b"")
    monkeypatch.setattr(chain, "w3", lambda: web)
    monkeypatch.setattr(chain, "_abi", lambda: [])
    monkeypatch.setattr(chain, "get_settings", lambda: SimpleNamespace(chain_id=31337))

    with pytest.raises(chain.ChainUnavailable, match="Bytecode kontrak tidak ditemukan") as error:
        chain.read_token(1, contract_address=address, expected_chain_id=31337)

    assert address in str(error.value) and "chainId 31337" in str(error.value)


def test_read_token_exposes_original_work_not_found_revert(monkeypatch):
    address = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
    revert = ContractLogicError(
        "execution reverted: custom error 'WorkNotFound(42)'",
        {"message": "custom error 'WorkNotFound(42)'", "data": "0xabf688ae" + "0" * 64},
    )
    web = FakeWeb3(error=revert)
    monkeypatch.setattr(chain, "w3", lambda: web)
    monkeypatch.setattr(chain, "_abi", lambda: [])
    monkeypatch.setattr(chain, "get_settings", lambda: SimpleNamespace(chain_id=31337))

    with pytest.raises(chain.ChainUnavailable) as error:
        chain.read_token(42, contract_address=address, expected_chain_id=31337)

    detail = str(error.value)
    assert "Token ID 42 tidak ditemukan" in detail
    assert "WorkNotFound(42)" in detail
    assert "0xabf688ae" in detail

from eth_account import Account
Account.enable_unaudited_hdwallet_features()
import sys
sys.path.append("d:/katalog-kuliner/backend")
from app.services import chain
from app.db import SessionLocal
from app.models import User

w3 = chain.w3()
mnemonic = "test test test test test test test test test test test junk"

print("=== DAFTAR AKUN HARDHAT BAWAAN ===")
with SessionLocal() as db:
    users = {u.wallet_address.lower(): u for u in db.query(User).filter(User.wallet_address.isnot(None)).all()}

    for i in range(6):
        acct = Account.from_mnemonic(mnemonic, account_path=f"m/44'/60'/0'/0/{i}")
        balance = w3.from_wei(w3.eth.get_balance(acct.address), "ether")
        nonce = w3.eth.get_transaction_count(acct.address, "latest")
        db_user = users.get(acct.address.lower())
        user_info = f"{db_user.email} ({db_user.role})" if db_user else "Belum terdaftar di aplikasi (SIAP PAKAI)"
        print(f"Account #{i}:")
        print(f"  Address    : {acct.address}")
        print(f"  Private Key: {acct.key.hex()}")
        print(f"  Saldo      : {balance} ETH")
        print(f"  Nonce      : {nonce}")
        print(f"  Di Aplikasi: {user_info}")
        print()

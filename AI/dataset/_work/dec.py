import base64
s = "CAESygEBxCJF1xBl5mnNHA-BddUYjuFAnVWdft1Zp14MwbvqPMQ_w9JhimdGd53yw0dpsiXMB9tWo1RLWmKJ1euUb-r_59FeuviBAhMGmYpJ8GQ_ZQkcAqzldxdCEasA2XPXDtB_QeqCXTvq7UJjNHL8ptgCUdMUQLRBIV5huE_-FTuSgs-7Tz7oFp_t4VIvlbIY1focYyuBnKyv-05WPGcBSRzzDqy4iE9zUoEF42uWGiTSDp4YYTEjEAmK30b-R48JXFN2FqhD6puTsV0E"
raw = base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
print(raw[:80])
print(b'http' in raw)

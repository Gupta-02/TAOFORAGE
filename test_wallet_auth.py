from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi.testclient import TestClient


def test_wallet_login_binds_origin_signer_and_one_time_challenge(tmp_path, monkeypatch):
    from sqlalchemy import update

    origin = "http://127.0.0.1:3000"
    monkeypatch.setenv("TAOFORGE_WALLET_ORIGIN", origin)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'wallet.db').as_posix()}")
    from api import app, db, wallet_challenges

    first, second = Account.create(), Account.create()
    headers = {"Origin": origin}
    keys = {"address": first.address}
    with TestClient(app) as client:
        def challenge(account):
            response = client.post("/api/v1/wallet/challenge", headers=headers,
                                   json={"address": account.address})
            return response.raise_for_status().json()

        def proof(challenge, account):
            signature = account.sign_message(encode_defunct(text=challenge["message"])).signature
            return {"nonce": challenge["nonce"], "signature": "0x" + signature.hex()}

        assert client.post("/api/v1/wallet/challenge", json=keys).status_code == 403
        details = challenge(first)
        assert origin in details["message"]
        endpoint = "/api/v1/wallet/verify"
        assert client.post(endpoint, headers=headers, json={**keys, **proof(details, second)}).status_code == 401
        signed = {**keys, **proof(details, first)}
        assert client.post(endpoint, headers={"Origin": "https://example.org"}, json=signed).status_code == 403
        token = client.post(endpoint, headers=headers, json=signed).raise_for_status().json()["token"]
        assert client.post(endpoint, headers=headers, json=signed).status_code == 401
        auth = {"Authorization": f"Bearer {token}"}
        assert client.get("/api/v1/state", headers=auth).json()["account"] == "wallet." + first.address.lower()
        workspace = client.post("/api/v1/workspaces", headers=auth, json={"name": "Wallet workspace"}).json()["id"]
        other = challenge(second)
        client.post(endpoint, headers=headers,
                    json={"address": second.address, **proof(other, second)}).raise_for_status()
        member = client.post(f"/api/v1/workspaces/{workspace}/members", headers=auth,
                             json={"name": second.address, "role": "viewer"})
        assert member.status_code == 201, member.text
        expired = challenge(first)
        with db.begin() as connection:
            connection.execute(update(wallet_challenges).where(wallet_challenges.c.nonce == expired["nonce"])
                               .values(expires=1))
        assert client.post(endpoint, headers=headers,
                           json={**keys, **proof(expired, first)}).status_code == 401
        client.post("/api/v1/logout", headers=auth).raise_for_status()
        assert client.get("/api/v1/state", headers=auth).status_code == 401


def test_native_bittensor_wallet_signs_wrapped_challenge(tmp_path, monkeypatch):
    import hashlib

    import sr25519

    from testnet_registration import ALPHABET, bittensor_public_key

    origin = "http://127.0.0.1:3000"
    monkeypatch.setenv("TAOFORGE_WALLET_ORIGIN", origin)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'native.db').as_posix()}")
    from api import app

    public, secret = sr25519.pair_from_seed(bytes(range(32)))
    payload = b"\x2a" + public
    checksum = hashlib.blake2b(b"SS58PRE" + payload, digest_size=64).digest()[:2]
    number = int.from_bytes(payload + checksum, "big")
    address = ""
    while number:
        number, digit = divmod(number, 58)
        address = ALPHABET[digit] + address
    assert bittensor_public_key(address) == public

    headers = {"Origin": origin}
    with TestClient(app) as client:
        details = client.post("/api/v1/wallet/bittensor/challenge", headers=headers,
                              json={"address": address}).raise_for_status().json()
        message = b"<Bytes>" + details["message"].encode() + b"</Bytes>"
        signature = sr25519.sign((public, secret), message)
        verify = "/api/v1/wallet/bittensor/verify"
        invalid = {"address": address, "nonce": details["nonce"], "signature": "0x02" + signature.hex()}
        assert client.post(verify, headers=headers, json=invalid).status_code == 401
        proof = {**invalid, "signature": "0x01" + signature.hex()}
        token = client.post(verify, headers=headers, json=proof).raise_for_status().json()["token"]
        assert client.post(verify, headers=headers, json=proof).status_code == 401
        assert client.get("/api/v1/state", headers={"Authorization": f"Bearer {token}"}).json()[
            "account"] == "bittensor." + address


def test_public_discovery_does_not_create_or_require_a_session(monkeypatch):
    from api import app, test_catalog

    async def get_snapshot():
        return {"network": "test", "subnets": [{"netuid": 1, "name": "Fixture"}]}

    monkeypatch.setattr(test_catalog, "get", get_snapshot)
    with TestClient(app) as client:
        discovery = client.get("/api/v1/subnets/discovery?network=test")
        assert discovery.status_code == 200
        assert discovery.json()["network"] == "test"
        assert client.post("/api/v1/subnets", json={"netuid": 1, "network": "test"}).status_code == 401

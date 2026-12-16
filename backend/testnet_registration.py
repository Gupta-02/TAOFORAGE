"""Prepare bounded Bittensor testnet hotkey registration instructions."""
from hashlib import blake2b
from decimal import Decimal

ALPHABET="123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def bittensor_public_key(address):
    if not 46<=len(address)<=50: return None
    try:
        value=0
        for char in address:
            value=value*58+ALPHABET.index(char)
        raw=value.to_bytes((value.bit_length()+7)//8,"big")
        raw=b"\0"*(len(address)-len(address.lstrip("1")))+raw
    except ValueError:
        return None
    if len(raw)==35 and raw[0]==42 and blake2b(b"SS58PRE"+raw[:-2]).digest()[:2]==raw[-2:]:
        return raw[1:-2]
    return None


def valid_hotkey(address):
    return bittensor_public_key(address) is not None


def commands(netuid:int,hotkey:str,maximum:Decimal):
    if not 1<=netuid<=65535 or not valid_hotkey(hotkey) or not maximum.is_finite() or maximum<=0:
        raise ValueError("Use a non-root testnet subnet, valid SS58 hotkey and positive TAO cap.")
    # Fixed-point decimal prevents shell syntax from entering the command.
    amount=format(maximum,"f")
    base=f"btcli tx burned-register --network test --netuid {netuid} --hotkey {hotkey} --max-burn-tao {amount}"
    return {"network":"test","netuid":netuid,"hotkey":hotkey,"max_burn_tao":amount,
            "preview_command":base+" --dry-run","submit_command":base,
            "status":"Prepared locally; no transaction submitted"}

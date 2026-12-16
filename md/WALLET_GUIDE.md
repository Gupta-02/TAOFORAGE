# Wallet access

Public chain browsing needs no session. Workspaces can use injected EVM
providers or supported native Bittensor signRaw providers. Signatures prove
ownership through a five-minute nonce bound to the frontend origin. TaoForge
does not request seed phrases or private keys. Account change, disconnect and
chain change events invalidate or recheck the session. Actual browser
extensions and native reconnect still need device-specific acceptance.

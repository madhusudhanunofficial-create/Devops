from __future__ import annotations

import base64
import hashlib
import io
import json
import os
from datetime import datetime
from typing import Any

import qrcode


ABI = [
    {
        "inputs": [
            {"internalType": "string", "name": "propertyId", "type": "string"},
            {"internalType": "bytes32", "name": "documentHash", "type": "bytes32"},
            {"internalType": "bytes32", "name": "courtTrailHash", "type": "bytes32"},
            {"internalType": "bytes32", "name": "encumbranceHash", "type": "bytes32"},
            {"internalType": "uint8", "name": "riskScore", "type": "uint8"},
            {"internalType": "uint8", "name": "riskLevel", "type": "uint8"},
            {"internalType": "string", "name": "outputLanguage", "type": "string"},
        ],
        "name": "storeVerification",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function",
    },
    {
        "inputs": [{"internalType": "string", "name": "propertyId", "type": "string"}],
        "name": "getVerification",
        "outputs": [
            {
                "components": [
                    {"internalType": "string", "name": "propertyId", "type": "string"},
                    {"internalType": "bytes32", "name": "documentHash", "type": "bytes32"},
                    {"internalType": "bytes32", "name": "courtTrailHash", "type": "bytes32"},
                    {"internalType": "bytes32", "name": "encumbranceHash", "type": "bytes32"},
                    {"internalType": "uint8", "name": "riskScore", "type": "uint8"},
                    {"internalType": "uint8", "name": "riskLevel", "type": "uint8"},
                    {"internalType": "string", "name": "outputLanguage", "type": "string"},
                    {"internalType": "uint256", "name": "timestamp", "type": "uint256"},
                    {"internalType": "address", "name": "verifier", "type": "address"},
                    {"internalType": "bool", "name": "exists", "type": "bool"},
                ],
                "internalType": "struct PropChainRegistry.VerificationRecord",
                "name": "",
                "type": "tuple",
            }
        ],
        "stateMutability": "view",
        "type": "function",
    },
]


def _qr_base64(verification_url: str) -> str:
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(verification_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


class BlockchainWriter:
    def __init__(self) -> None:
        # Mumbai RPC/explorer were deprecated; default to Polygon Amoy testnet.
        self.rpc = os.getenv("POLYGON_RPC_URL", "https://rpc-amoy.polygon.technology/")
        self.private_key = os.getenv("POLYGON_PRIVATE_KEY", "").strip()
        self.contract_address = os.getenv("CONTRACT_ADDRESS", "").strip()
        self._network_label = os.getenv("POLYGON_NETWORK_LABEL", "Polygon Amoy").strip() or "Polygon Amoy"

    def store_verification(self, data: dict[str, Any]) -> dict[str, Any]:
        document_bytes = data.get("document_bytes") or b""
        if isinstance(document_bytes, str):
            document_bytes = document_bytes.encode()
        court_data = data.get("court_trail") or {}
        encumbrance_data = data.get("encumbrance") or {}

        document_hash = hashlib.sha256(document_bytes).digest()
        court_trail_hash = hashlib.sha256(json.dumps(court_data, sort_keys=True).encode()).digest()
        encumbrance_hash = hashlib.sha256(json.dumps(encumbrance_data, sort_keys=True).encode()).digest()

        property_id = data.get("property_id", "") or ""
        risk_score = int(data.get("risk_score", 0) or 0)
        risk_level_str = (data.get("risk_level", "LOW") or "LOW").upper()
        output_language = data.get("output_language", "eng_Latn") or "eng_Latn"

        # RiskLevel enum index
        risk_level = 0 if risk_level_str == "LOW" else (1 if risk_level_str == "MEDIUM" else 2)

        # Try real Polygon write if keys are available.
        try:
            if not (self.private_key and self.contract_address):
                raise RuntimeError("missing_polygon_credentials")
            from web3 import Web3

            w3 = Web3(Web3.HTTPProvider(self.rpc, request_kwargs={"timeout": 15}))
            if not w3.is_connected():
                raise RuntimeError("polygon_not_connected")

            acct = w3.eth.account.from_key(self.private_key)
            contract = w3.eth.contract(address=Web3.to_checksum_address(self.contract_address), abi=ABI)
            nonce = w3.eth.get_transaction_count(acct.address)
            tx = contract.functions.storeVerification(
                property_id,
                document_hash,
                court_trail_hash,
                encumbrance_hash,
                risk_score,
                risk_level,
                output_language,
            ).build_transaction(
                {
                    "from": acct.address,
                    "nonce": nonce,
                    "gas": 500000,
                    "gasPrice": w3.eth.gas_price,
                }
            )
            signed = w3.eth.account.sign_transaction(tx, private_key=self.private_key)
            tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
            receipt_timeout = int((os.getenv("PROPCHAIN_TX_RECEIPT_TIMEOUT_SEC", "25") or "25"))
            receipt = None
            try:
                receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=receipt_timeout)
            except Exception:
                pass
            txh = tx_hash.hex()
            verification_url = f"https://propchain.verify/{txh}"
            return {
                "tx_hash": txh,
                "block_number": int(receipt.blockNumber) if receipt is not None else 0,
                "contract_address": self.contract_address,
                "qr_code_base64": _qr_base64(verification_url),
                "verification_url": verification_url,
                "timestamp": datetime.utcnow().isoformat(),
                "network": self._network_label,
                "document_hash_hex": "0x" + document_hash.hex(),
                "court_trail_hash_hex": "0x" + court_trail_hash.hex(),
                "encumbrance_hash_hex": "0x" + encumbrance_hash.hex(),
            }
        except Exception:
            # Demo fallback: deterministic mock tx hash
            mock_hash = "0x" + hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()
            verification_url = f"https://propchain.verify/{mock_hash}"
            return {
                "tx_hash": mock_hash,
                "block_number": 0,
                "contract_address": self.contract_address or "demo_contract",
                "qr_code_base64": _qr_base64(verification_url),
                "verification_url": verification_url,
                "timestamp": datetime.utcnow().isoformat(),
                "network": "demo_mode",
                "document_hash_hex": "0x" + document_hash.hex(),
                "court_trail_hash_hex": "0x" + court_trail_hash.hex(),
                "encumbrance_hash_hex": "0x" + encumbrance_hash.hex(),
            }


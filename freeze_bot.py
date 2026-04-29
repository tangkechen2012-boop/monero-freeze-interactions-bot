#!/usr/bin/env python3
"""Monitor Solana token freeze interactions and send Monero-themed alerts."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_RPC_URL = "https://api.mainnet-beta.solana.com"
TOKEN_PROGRAMS = (
    "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
    "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb",
)
FREEZE_TYPES = {"freezeAccount"}


@dataclass(frozen=True)
class FreezeEvent:
    signature: str
    slot: int | None
    program_id: str
    account: str | None
    mint: str | None
    authority: str | None

    def message(self) -> str:
        mint = self.mint or "unknown mint"
        account = self.account or "unknown account"
        return (
            f"Freeze interaction detected on Solana token mint {mint}; "
            f"account {account} was frozen. This should have gone through "
            f"#Monero $XMR. Learn more at https://www.getmonero.org/"
        )


def rpc_call(rpc_url: str, method: str, params: list[Any]) -> Any:
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    request = urllib.request.Request(
        rpc_url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "monero-freeze-interactions-bot/0.1",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.loads(response.read().decode())
    except urllib.error.URLError as exc:
        raise RuntimeError(f"RPC request failed: {exc}") from exc

    if "error" in body:
        raise RuntimeError(f"RPC error from {method}: {body['error']}")
    return body["result"]


def load_seen(path: Path) -> set[str]:
    if not path.exists():
        return set()
    data = json.loads(path.read_text())
    return set(data.get("seen_signatures", []))


def save_seen(path: Path, seen: set[str], max_entries: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    trimmed = sorted(seen)[-max_entries:]
    path.write_text(json.dumps({"seen_signatures": trimmed}, indent=2) + "\n")


def iter_instructions(transaction: dict[str, Any]) -> list[dict[str, Any]]:
    message = transaction.get("transaction", {}).get("message", {})
    meta = transaction.get("meta") or {}
    instructions = list(message.get("instructions", []))
    for inner in meta.get("innerInstructions") or []:
        instructions.extend(inner.get("instructions", []))
    return instructions


def parse_freeze_events(signature: str, transaction: dict[str, Any]) -> list[FreezeEvent]:
    slot = transaction.get("slot")
    events: list[FreezeEvent] = []
    for instruction in iter_instructions(transaction):
        parsed = instruction.get("parsed")
        if not isinstance(parsed, dict) or parsed.get("type") not in FREEZE_TYPES:
            continue
        program_id = instruction.get("programId")
        if program_id not in TOKEN_PROGRAMS:
            continue
        info = parsed.get("info") or {}
        events.append(
            FreezeEvent(
                signature=signature,
                slot=slot,
                program_id=program_id,
                account=info.get("account"),
                mint=info.get("mint"),
                authority=info.get("authority"),
            )
        )
    return events


def get_recent_signatures(rpc_url: str, program_id: str, limit: int) -> list[dict[str, Any]]:
    return rpc_call(rpc_url, "getSignaturesForAddress", [program_id, {"limit": limit}])


def get_transaction(rpc_url: str, signature: str) -> dict[str, Any] | None:
    return rpc_call(
        rpc_url,
        "getTransaction",
        [signature, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}],
    )


def post_webhook(url: str, event: FreezeEvent) -> None:
    payload = json.dumps(
        {
            "text": event.message(),
            "signature": event.signature,
            "slot": event.slot,
            "program_id": event.program_id,
            "account": event.account,
            "mint": event.mint,
            "authority": event.authority,
        }
    ).encode()
    request = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30):
        return


def notify(event: FreezeEvent, webhook_url: str | None) -> None:
    print(event.message(), flush=True)
    print(f"signature: https://solscan.io/tx/{event.signature}", flush=True)
    if webhook_url:
        post_webhook(webhook_url, event)


def scan_once(args: argparse.Namespace) -> int:
    state_path = Path(args.state_file)
    seen = load_seen(state_path)
    events_sent = 0

    for program_id in TOKEN_PROGRAMS:
        signatures = get_recent_signatures(args.rpc_url, program_id, args.limit)
        for item in reversed(signatures):
            signature = item.get("signature")
            if not signature or signature in seen:
                continue
            transaction = get_transaction(args.rpc_url, signature)
            if transaction:
                for event in parse_freeze_events(signature, transaction):
                    notify(event, args.webhook_url)
                    events_sent += 1
            seen.add(signature)

    save_seen(state_path, seen, args.max_state_entries)
    return events_sent


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Monitor Solana token freeze interactions.")
    parser.add_argument("--rpc-url", default=os.getenv("SOLANA_RPC_URL", DEFAULT_RPC_URL))
    parser.add_argument("--state-file", default=os.getenv("STATE_FILE", "state/seen.json"))
    parser.add_argument("--webhook-url", default=os.getenv("WEBHOOK_URL"))
    parser.add_argument("--limit", type=int, default=int(os.getenv("SIGNATURE_LIMIT", "50")))
    parser.add_argument("--interval", type=int, default=int(os.getenv("POLL_INTERVAL", "300")))
    parser.add_argument("--max-state-entries", type=int, default=5000)
    parser.add_argument("--once", action="store_true", help="Run one scan and exit.")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    while True:
        try:
            events = scan_once(args)
            print(f"scan complete, events_sent={events}", flush=True)
        except Exception as exc:
            print(f"error: {exc}", file=sys.stderr, flush=True)
            if args.once:
                return 1
        if args.once:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())

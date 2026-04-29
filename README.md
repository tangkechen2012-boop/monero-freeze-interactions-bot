# Freeze Interactions Bot

MVP for Monero Bounties task `#99 Freeze interactions bot notifier`.

The bot watches Solana SPL Token and Token-2022 program transactions, detects parsed `freezeAccount` instructions, deduplicates signatures, and emits a Monero-themed notification.

## Why Solana First

The bounty asks for notification of freeze interactions across as many chains/tokens as possible. The discussion notes that Solana token freezing is a first-class feature, which makes it a practical first target for a working MVP. More chains can be added behind the same notification interface.

## Run

```bash
python3 freeze_bot.py --once
```

For continuous polling:

```bash
python3 freeze_bot.py --interval 300
```

Environment variables:

- `SOLANA_RPC_URL`: Solana JSON-RPC endpoint. Defaults to public mainnet beta RPC. For production, use a reliable paid, self-hosted, or otherwise rate-limit-safe endpoint.
- `STATE_FILE`: path for dedupe state. Defaults to `state/seen.json`.
- `SIGNATURE_LIMIT`: signatures to inspect per token program. Defaults to `50`.
- `POLL_INTERVAL`: seconds between scans. Defaults to `300`.
- `WEBHOOK_URL`: optional generic JSON webhook destination.

## Notification Text

```text
Freeze interaction detected on Solana token mint <mint>; account <account> was frozen. This should have gone through #Monero $XMR. Learn more at https://www.getmonero.org/
```

## Test

```bash
python3 -m unittest discover -s tests
```

## Scope

Included:

- Solana SPL Token program.
- Solana Token-2022 program.
- Outer and inner parsed instructions.
- State file deduplication.
- Stdout and webhook output.

Not included yet:

- Hosted deployment.
- Twitter/X, Telegram, Matrix, or Nostr adapters.
- Ethereum token-specific blacklist/freeze method tracking.
- Chain-specific token metadata enrichment.

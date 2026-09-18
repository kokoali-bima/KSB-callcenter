# 🏥 Call Center Darurat — Kabupaten KSB
# FreePBX/Asterisk + GSM Gateway + WireGuard VPN

Sistem call center darurat kesehatan dengan 10 Puskesmas, GSM Gateway 16 port, dan monitoring realtime.

## 📁 Struktur Repo

```
call-center/
├── configs/
│   ├── asterisk/           # Konfigurasi Asterisk/FreePBX
│   │   ├── extensions_custom.conf
│   │   ├── manager.conf
│   │   ├── cdr_adaptive_odbc.conf
│   │   └── queues_custom.conf
│   ├── wireguard/          # WireGuard VPN configs
│   │   ├── server/wg0.conf
│   │   └── clients/        # 1 config per Puskesmas
│   ├── yealink/            # Auto-provisioning IP Phone
│   │   └── templates/
│   └── freepbx/            # FreePBX bulk config via API/CLI
│       ├── extensions.csv
│       ├── inbound_routes.csv
│       └── trunks.csv
├── services/
│   ├── ami-tracker/        # Python AMI Listener + WebSocket
│   │   ├── tracker.py
│   │   ├── requirements.txt
│   │   └── tracker.service
│   └── cdr-sync/           # CDR sync ke server API
│       ├── cdr_sync.py
│       ├── requirements.txt
│       └── cdr_sync.service
├── scripts/
│   ├── 01-install-freepbx.sh
│   ├── 02-setup-asterisk-configs.sh
│   ├── 03-import-freepbx-bulk.sh
│   ├── 04-setup-wireguard.sh
│   ├── 05-setup-services.sh
│   └── deploy-all.sh       # Master deploy script
├── docs/
│   ├── implementation-plan.html
│   ├── tracking-dan-mapping.html
│   └── LLD-*.jpeg
├── .env.example             # Environment variables template
├── .gitignore
└── README.md
```

## 🚀 Quick Deploy

```bash
# 1. Clone repo
git clone https://github.com/your-org/ksb-call-center.git
cd ksb-call-center

# 2. Copy & edit environment
cp .env.example .env
nano .env

# 3. Deploy semua
sudo bash scripts/deploy-all.sh
```

## 📋 Yang Perlu Diedit Setelah Clone

Sebelum deploy, edit file `.env` dengan data aktual:
- IP address server FreePBX
- Nomor SIM card GSM (10 nomor Puskesmas)
- WireGuard keys (di-generate otomatis oleh script)
- Password extensions
- API key server aplikasi web

## 📖 Dokumentasi

- [Implementation Plan](docs/implementation-plan.html) — Rencana implementasi lengkap
- [Tracking & Mapping](docs/tracking-dan-mapping.html) — Realtime tracking & GSM mapping

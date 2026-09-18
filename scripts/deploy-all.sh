#!/bin/bash
# ═══════════════════════════════════════════════════════════
# MAIN DEPLOYMENT SCRIPT — Call Center KSB
# ═══════════════════════════════════════════════════════════

set -e

echo "======================================================"
echo "🏥 Starting KSB Call Center Deployment"
echo "======================================================"

# 1. Check .env file
if [ ! -f "../.env" ]; then
    echo "❌ ERROR: .env file not found!"
    echo "Please copy .env.example to .env and fill in the values."
    exit 1
fi
source ../.env

# 2. Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "❌ ERROR: Please run as root (sudo bash scripts/deploy-all.sh)"
    exit 1
fi

# 3. Setup Asterisk Configs
echo "⚙️ Setting up Asterisk configs..."
cp ../configs/asterisk/extensions_custom.conf /etc/asterisk/
cp ../configs/asterisk/queues_custom.conf /etc/asterisk/
cp ../configs/asterisk/cdr_adaptive_odbc.conf /etc/asterisk/

# Process manager.conf with sed to inject secrets
sed -e "s/__AMI_SECRET__/${AMI_SECRET}/g" \
    -e "s/__AMI_DASHBOARD_SECRET__/${AMI_SECRET}/g" \
    ../configs/asterisk/manager.conf > /etc/asterisk/manager.conf

chown asterisk:asterisk /etc/asterisk/*.conf
chmod 664 /etc/asterisk/*.conf
asterisk -rx "core reload"
echo "✅ Asterisk configs reloaded!"

# 4. Process FreePBX Bulk Import files
echo "⚙️ Preparing FreePBX Bulk Import files..."
# Extensions
sed -e "s/__EXT_PASS_101__/${EXT_PASS_101}/g" \
    -e "s/__EXT_PASS_102__/${EXT_PASS_102}/g" \
    -e "s/__EXT_PASS_201__/${EXT_PASS_201}/g" \
    -e "s/__EXT_PASS_202__/${EXT_PASS_202}/g" \
    -e "s/__EXT_PASS_203__/${EXT_PASS_203}/g" \
    -e "s/__EXT_PASS_204__/${EXT_PASS_204}/g" \
    -e "s/__EXT_PASS_205__/${EXT_PASS_205}/g" \
    -e "s/__EXT_PASS_206__/${EXT_PASS_206}/g" \
    -e "s/__EXT_PASS_207__/${EXT_PASS_207}/g" \
    -e "s/__EXT_PASS_208__/${EXT_PASS_208}/g" \
    -e "s/__EXT_PASS_209__/${EXT_PASS_209}/g" \
    -e "s/__EXT_PASS_210__/${EXT_PASS_210}/g" \
    ../configs/freepbx/extensions.csv > /tmp/extensions_ready.csv

# Inbound Routes
sed -e "s/__SIM_SLOT_01__/${SIM_SLOT_01}/g" \
    -e "s/__SIM_SLOT_02__/${SIM_SLOT_02}/g" \
    -e "s/__SIM_SLOT_03__/${SIM_SLOT_03}/g" \
    -e "s/__SIM_SLOT_04__/${SIM_SLOT_04}/g" \
    -e "s/__SIM_SLOT_05__/${SIM_SLOT_05}/g" \
    -e "s/__SIM_SLOT_06__/${SIM_SLOT_06}/g" \
    -e "s/__SIM_SLOT_07__/${SIM_SLOT_07}/g" \
    -e "s/__SIM_SLOT_08__/${SIM_SLOT_08}/g" \
    -e "s/__SIM_SLOT_09__/${SIM_SLOT_09}/g" \
    -e "s/__SIM_SLOT_10__/${SIM_SLOT_10}/g" \
    -e "s/__SIM_SLOT_11__/${SIM_SLOT_11}/g" \
    -e "s/__SIM_SLOT_12__/${SIM_SLOT_12}/g" \
    ../configs/freepbx/inbound_routes.csv > /tmp/inbound_routes_ready.csv

echo "✅ Import files ready at /tmp/extensions_ready.csv and /tmp/inbound_routes_ready.csv"
echo "   (You can import them via FreePBX GUI > Bulk Handler)"

# 5. Setup Python Tracker Service
echo "⚙️ Setting up AMI Tracker Service..."
cd ../services/ami-tracker
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
cp tracker.service /etc/systemd/system/ksb-tracker.service
systemctl daemon-reload
systemctl enable ksb-tracker
systemctl restart ksb-tracker
echo "✅ AMI Tracker Service installed and started!"

echo "======================================================"
echo "🎉 Deployment scripts finished!"
echo "Next steps:"
echo "1. Go to FreePBX Web GUI > Bulk Handler"
echo "2. Import /tmp/extensions_ready.csv"
echo "3. Import /tmp/inbound_routes_ready.csv"
echo "4. Click 'Apply Config' in FreePBX"
echo "======================================================"

#!/bin/bash
cd ~/gtm-project
source .venv/bin/activate

echo "================================================="
echo "🔥 DAILY 200 EMAIL ENGINE STARTING: $(date)"
echo "================================================="

# Step 1: Harvest fresh leads (HN)
echo "📥 Harvesting HackerNews..."
python build_200_peak.py

# Step 2: Send 200 GTM Emails
echo "🎯 Sending 200 Sniper Emails..."
python 7_sniper_engine.py

# Step 3: Send 200 Sebastian Emails (if link exists)
if grep -q "INSERT_YOUR_GUMROAD_LINK_HERE" .master_env; then
    echo "⏭️ Skipping Sebastian (No Gumroad link in .master_env)"
else
    echo "💸 Sending 200 Sebastian Emails..."
    python somosgenia_engine.py
fi

echo "================================================="
echo "✅ DAILY ENGINE FINISHED: $(date)"
echo "================================================="

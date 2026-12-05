#!/bin/bash
cd ~/gtm-project
source .venv/bin/activate

echo "================================================="
echo "🚀 LAUNCHING FULL GTM SYSTEM"
echo "================================================="

# Step 1: Build 200 Peak Leads
echo "📥 [1/4] Building 200 Peak Verified Leads (6 months of HN)..."
python build_200_peak.py

# Step 2: Run Sniper Engine (20 emails)
echo "🎯 [2/4] Running Sniper Engine for GTM roles..."
python 7_sniper_engine.py

# Step 3: Sebastian Campaign
echo "💸 [3/4] Preparing Sebastian's Campaign..."
read -p "Paste Sebastian's Gumroad Affiliate Link (or press Enter to skip): " AFF_LINK

if [ -n "$AFF_LINK" ]; then
    sed -i "s|AFFILIATE_LINK=.*|AFFILIATE_LINK=\"$AFF_LINK\"|" .master_env
    echo "✅ Link saved. Blasting AI creators..."
    python somosgenia_engine.py
else
    echo "⏭️ Skipping Sebastian's campaign (no link provided)."
fi

# Step 4: Launch CRM Dashboard
echo "📊 [4/4] Launching Streamlit CRM in the background..."
nohup streamlit run 4_crm_dashboard.py > /dev/null 2>&1 &
echo "✅ CRM is live at http://localhost:8501"

echo "================================================="
echo "✅ ALL SYSTEMS FINISHED."
echo "================================================="

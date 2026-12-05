#!/bin/bash
cd ~/gtm-project
source .venv/bin/activate

echo "⏰ RUNNING GTM ENGINE"
python 1_lead_harvester.py
# Note: The AI Copilot requires manual input for websites, so we skip it in the auto-runner
python 3_smtp_blaster.py
echo "✅ DONE"

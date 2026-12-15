#!/bin/bash
cd "$(dirname "$0")"
pip install -q -r requirements.txt
streamlit run app.py --server.headless true

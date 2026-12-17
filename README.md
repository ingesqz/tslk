# TSLK Swimming Records

This repository contains the TSLK swimming club records website.

## 🌐 Website

Visit the live website: **[https://ingesqz.github.io/tslk](https://ingesqz.github.io/tslk)**

## 📁 Project Structure

- `www/` - Website generation scripts
- `EndResult/` - Excel data files with swimming records
- `index.html` - Generated website (for GitHub Pages)
- `deploy.sh` - Deployment script

## 🔄 Updates

Run from the local results archive with the dependencies in requirements.txt.

1. Archive the previous exports in Rawdata/Org as workbooks or a ZIP. Put the new grdRanking workbooks in Rawdata.
2. Run `python3 analyze_new_records.py` to preview changes. The local Statistics files preserve past results and break points ties. For new swimmers, supply full display names mapped to Male or Female in the local swimmer_categories.json. Check competition categories against source data and review top-ten entrants before applying.
3. Run `python3 analyze_new_records.py --apply` once to update the summary, date, Statistics and EndResult. Run `bash deploy.sh` to build both HTML copies.
4. Check the summary and generated tables. Commit EndResult, NEW_RECORDS_SUMMARY.md, results_date.txt and both HTML copies. Keep new raw exports, the category lookup and full statistics local. The public checkout contains historical inputs only.
5. Push to main and verify the GitHub Pages deployment.

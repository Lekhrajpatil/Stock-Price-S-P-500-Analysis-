# 🔴 DEPLOYMENT ERROR FIX: "Data directory not found"

## **Why This Happens**

When you see this error on Streamlit Cloud:
```
❌ Data directory not found: individual_stocks_5yr
⚠️ No data available. Please ensure CSV files exist in 'individual_stocks_5yr/' directory.
```

**Causes:**
1. ❌ **CSV files not pushed to GitHub** (most common!)
2. ❌ **Hardcoded Windows paths** (fixed in your code)
3. ❌ **Wrong entry file** (should be `streamlit_app.py`)
4. ❌ **.gitignore blocking data files** (fixed)

---

## **SOLUTION: Complete Steps (Copy-Paste)**

### **Step 1: Open Terminal in Your Project Folder**
```bash
# Navigate to: c:\Users\patil\Downloads\Pancard_tampering-main\S&P_resources (1)
cd "c:\Users\patil\Downloads\Pancard_tampering-main\S&P_resources (1)"
```

### **Step 2: Check Git Status**
```bash
git status
```

**Look for this output:**
- ❌ If `individual_stocks_5yr/` is NOT shown → CSV files aren't tracked!
- ✅ If files are shown in red → Good, they need to be committed

### **Step 3: Force Add All CSV Files to Git**
```bash
# Remove old tracking (if any)
git rm --cached individual_stocks_5yr/ 2>nul

# Add all CSV files
git add individual_stocks_5yr/*.csv

# Verify they're added
git status
```

**Expected output:**
```
On branch main
Your branch is up to date with 'origin/main'.

Changes to be committed:
  (use "git restore --staged <file>..." to unstage)
        new file:   individual_stocks_5yr/A_data.csv
        new file:   individual_stocks_5yr/AAL_data.csv
        new file:   individual_stocks_5yr/AAPL_data.csv
        ... (470+ more files)
```

### **Step 4: Commit the Changes**
```bash
git commit -m "Add S&P 500 stock CSV data files for deployment"
```

### **Step 5: Push to GitHub**
```bash
git push origin main
```

**Expected output:**
```
Counting objects: 520, done.
Delta compression using up to 8 threads.
Compressing objects: 100%, done.
Writing objects: 100%, done.
... 
 create mode 100644 individual_stocks_5yr/A_data.csv
 create mode 100644 individual_stocks_5yr/AAL_data.csv
 create mode 100644 individual_stocks_5yr/AAPL_data.csv
 ... (470+ more)
```

---

## **Step 6: Test Locally Before Deploying**

```bash
# Make sure you're in the right directory
cd "c:\Users\patil\Downloads\Pancard_tampering-main\S&P_resources (1)"

# Option A: Run streamlit_app.py (RECOMMENDED for deployment)
streamlit run streamlit_app.py

# Option B: Run app.py (now fixed with cross-platform paths)
streamlit run app.py
```

**You should see:**
```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
```

✅ **No "Data directory not found" error?** → Good! Move to Step 7.

---

## **Step 7: Verify All Files Before Deploying**

Open VS Code file explorer and verify:
```
your-project/
├── streamlit_app.py              ← Main deployment file
├── app.py                        ← Alternative (now fixed)
├── requirements.txt              ← All dependencies
├── DEPLOYMENT_CHECKLIST.md       ← (new file I created)
├── DEPLOYMENT_ERROR_FIX.md       ← (this file)
├── .streamlit/
│   └── config.toml               ← Streamlit configuration
├── .gitignore                    ← Updated (CSV files NOT ignored)
└── individual_stocks_5yr/        ← ✅ Contains 470+ CSV files!
    ├── A_data.csv
    ├── AAL_data.csv
    ├── AAPL_data.csv
    └── ... (470+ total)
```

**If `individual_stocks_5yr/` is empty or missing:**
- Extract or copy your CSV files there!
- Then: `git add individual_stocks_5yr/*.csv && git commit -m "Add data" && git push`

---

## **Step 8: Deploy on Streamlit Cloud**

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Click **"Create app"**
3. Select your GitHub repository
4. **Main file path**: Type `streamlit_app.py` ← **Important!**
5. Click **"Deploy"**

Wait 1-2 minutes for deployment...

---

## **After Deployment: Check Logs**

If it's still failing:

1. Go to your app on Streamlit Cloud
2. Click the **≡** menu (top right) → **"Manage app"**
3. Click **"Settings"** → **"Reboot app"** or **"Redeploy"**
4. Click **"Logs"** tab to see what's happening

**Common log messages:**
- ✅ `Data directory: .../individual_stocks_5yr` → Found!
- ❌ `FileNotFoundError: [Errno 2] No such file or directory` → CSV files not pushed
- ❌ `ModuleNotFoundError: No module named 'plotly'` → requirements.txt issue

---

## **Quick Diagnostic Script**

Run this in your terminal to check everything at once:

```bash
# Windows PowerShell
Write-Host "=== Checking Deployment Status ===" -ForegroundColor Cyan
Write-Host ""

# 1. Check if directory exists
if (Test-Path "individual_stocks_5yr") {
    Write-Host "✓ Data directory found" -ForegroundColor Green
    $csvCount = (Get-ChildItem "individual_stocks_5yr/*.csv" -ErrorAction SilentlyContinue).Count
    Write-Host "✓ CSV files: $csvCount" -ForegroundColor Green
} else {
    Write-Host "✗ Data directory NOT found!" -ForegroundColor Red
}

# 2. Check if files are tracked by git
Write-Host ""
Write-Host "=== Git Status ===" -ForegroundColor Cyan
$gitStatus = (git status --porcelain | Where-Object { $_ -match 'individual_stocks_5yr' }).Count
Write-Host "Files in staging: $gitStatus" -ForegroundColor Yellow

# 3. Check key files exist
Write-Host ""
Write-Host "=== Required Files ===" -ForegroundColor Cyan
@('streamlit_app.py', 'app.py', 'requirements.txt', '.gitignore') | ForEach-Object {
    if (Test-Path $_) {
        Write-Host "✓ $_" -ForegroundColor Green
    } else {
        Write-Host "✗ $_ MISSING" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "=== Ready for Deployment! ===" -ForegroundColor Green
```

---

## **Still Stuck? Try This**

```bash
# Force a fresh deployment
git add .
git commit -m "Force deployment fix"
git push origin main

# Then in Streamlit Cloud:
# 1. Click 3-dot menu
# 2. Click "Delete app"
# 3. Wait 5 minutes
# 4. Create the app again
# 5. This forces a fresh checkout from GitHub
```

---

## **Key Things to Remember**

| Issue | Fix |
|-------|-----|
| "Data directory not found" | Push CSV files: `git add individual_stocks_5yr/*.csv && git push` |
| App works locally, fails on cloud | Check `.gitignore` isn't excluding data |
| "ModuleNotFoundError" | Update `requirements.txt` with missing package |
| Wrong file path | Use `streamlit_app.py` as main file in Streamlit Cloud settings |
| Still fails after pushing | Click "Reboot app" in Streamlit Cloud dashboard |

---

**🎉 Once you see your app running without errors on Streamlit Cloud → You're done! Congratulations!**

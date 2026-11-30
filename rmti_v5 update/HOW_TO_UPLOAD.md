# RMTI logo update: what to upload, where, how

## What is in this folder
RMTI_v5_site/RMTI_v5_site/
  app.py                      (REPLACES existing file)  logo on every page
  rmti_ui.py                  (REPLACES existing file)  adds home_logo() and static_logo()
  media/RMTI_3D_logo.mp4      (NEW, 100 KB)             animated logo, home page
  media/RMTI_logo_static.png  (NEW, 120 KB)             static logo, all other pages
home_py_edit.txt              (one manual edit in views/home.py, removes ambient sound)

The folder structure matches your repo, so GitHub puts every file in the right place.

## Part A: upload the 4 files (about 3 minutes)
1. Unzip this folder on your computer.
2. Open https://github.com/drmarolla/RMTI_API and click the "main" branch.
3. Click "Add file" > "Upload files".
4. Open the unzipped folder, then drag the single folder "RMTI_v5_site" into the GitHub upload box.
   (Drag the folder itself, not the files inside it. GitHub keeps the paths.)
5. Wait until you see the 4 files listed:
     RMTI_v5_site/RMTI_v5_site/app.py
     RMTI_v5_site/RMTI_v5_site/rmti_ui.py
     RMTI_v5_site/RMTI_v5_site/media/RMTI_3D_logo.mp4
     RMTI_v5_site/RMTI_v5_site/media/RMTI_logo_static.png
6. Commit message: "Add animated home logo and static logo on all pages".
   Choose "Commit directly to the main branch" and click "Commit changes".

## Part B: remove the ambient sound in views/home.py (about 2 minutes)
1. In GitHub open RMTI_v5_site/RMTI_v5_site/views/home.py and click the pencil (Edit).
2. Follow home_py_edit.txt: delete one block and paste the replacement.
3. Click "Commit changes".
Do NOT replace home.py with a copy from chat. The copy you pasted ended mid-file
(at p_cols = st.columns(4)), so overwriting would lose the pillar cards.

## Part C: check the site
1. Streamlit redeploys automatically in 1-2 minutes. If not: app menu > "Reboot app".
2. Hard refresh (Ctrl+Shift+R).
3. Home: animated logo top-left, hover glows, click pauses/plays.
   Any other page: static logo top-left, next to the three buttons.

## If something goes wrong
- App shows an error: on GitHub open the commit, click "Revert". The site returns to the previous version.
- No logo appears: check that the media/ files are in RMTI_v5_site/RMTI_v5_site/media/
  (the same folder as your existing media files), not in a second nested folder.
- Logo looks too big or small: in app.py change home_logo(150) or static_logo(230).

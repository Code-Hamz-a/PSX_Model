# Deep learning training on Google Colab

LSTM aur Transformer models Google Colab ke free GPU (T4) par train hote hain. Laptop par
sirf data tayyar hota hai aur results dekhe jate hain.

```
Laptop                         Google Drive / Colab                    Laptop
psx-export-colab  ──upload──▶  colab_bundle.zip ─▶ notebook train ─▶  psx_dl_results.zip ──▶ dashboard
```

## Step 1 (laptop): bundle banayein

```
.venv\Scripts\psx-export-colab
```

Ye `dist\colab_bundle.zip` (~135 MB) banata hai. Is mein code, configs, notebook, compact data
(`dl_dataset.parquet`) aur muqable ke liye LightGBM ke results hote hain.

Agar `psx-export-colab` command na mile (package dobara install na hua ho), to ye chalayein:
`.venv\Scripts\python -m psx_ai.dl.export`

## Step 2 (Google Drive): upload karein

1. https://drive.google.com kholein.
2. **New, phir Folder** se folder banayein, naam bilkul **PSX_AI** rakhein.
3. `dist\colab_bundle.zip` ko us folder mein upload kar dein.

## Step 3 (Colab): notebook kholein

1. https://colab.research.google.com kholein.
2. **File, phir Upload notebook** se project ki file `notebooks\train_dl_colab.ipynb` chunein.
3. **Runtime, phir Change runtime type**, aur **T4 GPU** select kar ke Save karein.

## Step 4 (Colab): cells chalayein, upar se neeche

| Cell | Kya hota hai | Waqt (andaza) |
|---|---|---|
| 1. Check the GPU | "Tesla T4" likha aana chahiye | foran |
| 2. Mount Drive | Drive ki ijazat dein | 30 sec |
| 3–4. Unpack + install | | 1–2 min |
| 5. Smoke test | Har cheez chal rahi hai ya nahi, ye check hota hai | ~1 min |
| 6. LSTM | 9 test years (2018–2026) aur final model | takreeban 30–60 min |
| 7. Transformer | Isi tarah | takreeban 1–2 ghante |
| 8. Comparison | LightGBM, LSTM, Transformer aur Ensemble ki table | 1 min |
| 9. Results zip | `PSX_AI/psx_dl_results.zip` banti hai | 1 min |

Waqt sirf andaza hai. Laptop ke CPU par 1 epoch LSTM ke liye ~3 min aur Transformer ke liye
~12 min ka laga tha, aur GPU is se kai guna tez hota hai.

### Agar Colab beech mein disconnect ho jaye

Ye aam baat hai. Kuch nahi bigarta:
1. **Runtime, phir Reconnect** karein (ya page refresh karein).
2. Cells **2, 3, 4** dobara chalayein.
3. Jo training cell chal raha tha (6 ya 7) wohi **dobara chalayein**.

Jo saal mukammal ho chuke hain wo skip ho jayenge, aur adhoora saal apne aakhri epoch se aage
chalega. Har cheez Drive par `PSX_AI/runs/` mein save hoti hai.

## Step 5 (laptop): results laayein

1. Drive se `PSX_AI/psx_dl_results.zip` download karein.
2. Usay **PSX_Project folder ke andar** extract karein (right-click, Extract All, aur folder
   `C:\Users\hamza.arif\Desktop\PSX_Project` chunein). Is se `models\dl_lstm_h5`,
   `models\dl_lstm_h20`, `models\dl_transformer_*` aur `reports\model_comparison.md` aa jayenge.
3. Ensemble ke nateeje aur aaj ke signals naye LSTM se dobara banayein:
   ```
   .venv\Scripts\psx-evaluate-ensemble
   .venv\Scripts\psx-predict
   ```
4. API restart karein (`psx-api` wali window band kar ke dobara chalayein), phir dashboard par
   **Model Performance** kholein. Upar LightGBM, LSTM aur Transformer ke buttons aur muqable ki
   table dikhegi.

## Nateeje kaise parhein

- **AUC:** 0.50 matlab sikka uchhalna. LightGBM ka 0.556 (5-din) aur 0.567 (20-din) hai.
  0.005 se kam ka farq shor (noise) hai.
- **Ensemble** (LightGBM aur DL ka average) aksar dono se thora behtar hota hai. Agar aisa hua
  to live signals ensemble se banayenge.
- Deep learning ka LightGBM se **behtar hona zaroori nahi**. Tabular data par aksar LightGBM
  hi jeet-ta hai. Faisla [reports/model_comparison.md](../reports/model_comparison.md) dekh
  kar karenge.

## Settings

[configs/dl.yaml](../configs/dl.yaml): sequence length (60 din), model size, epochs, batch size.
Tabdeeli ke baad `psx-export-colab` dobara chalayein aur nayi zip upload karein. Purane
nateeje istemal na hon, is ke liye Drive par `PSX_AI/runs/models/dl_<model>` folder delete kar dein.

## Kitni dafa retrain karein

- **LSTM:** mahine mein ek dafa Colab par. 60 din se purana hone par live signals khud sirf
  LightGBM par chale jate hain, aur dashboard par source mein ye likha aata hai.
- **LightGBM:** hafte mein ek dafa laptop par `psx-daily --retrain`.

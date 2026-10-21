# GPU Desktop Setup Guide (training machine)

Ye guide training wale desktop ke liye hai. Is ke steps tarteeb se karein.

## Step 1: GPU check karein

1. `Ctrl + Shift + Esc` daba kar Task Manager kholein, phir **Performance** tab mein **GPU** dekhein.
2. Note karein:
   - GPU ka naam, jaise "NVIDIA GeForce RTX 3060"
   - **Dedicated GPU memory (VRAM)**, jaise 12 GB

| VRAM | Kya chalega |
|---|---|
| 4 GB | LightGBM/XGBoost, chhota LSTM |
| 6 to 8 GB | LSTM/GRU, chhote Transformers, FinBERT (chhote batch) |
| 12 GB ya ziada | Transformers aur FinBERT aaram se |

**Zaroori:** GPU **NVIDIA** ka hona chahiye. AMD ya Intel GPU par PyTorch ki CUDA training nahi chalti.

## Step 2: NVIDIA driver update karein

1. https://www.nvidia.com/Download/index.aspx par apna GPU select kar ke latest driver install karein.
2. Restart karein.
3. PowerShell kholein aur ye command chalayein:
   ```
   nvidia-smi
   ```
   Is ka output ek table hoga jis mein GPU ka naam, memory aur "CUDA Version" likha hoga.
   **Is output ka screenshot mujhe bhej dein.**

CUDA Toolkit alag se install karne ki **zaroorat nahi**. PyTorch apna CUDA khud saath lata hai.

## Step 3: Software install karein

1. **Python 3.12** https://www.python.org/downloads/ se install karein.
   - Install karte waqt **"Add python.exe to PATH"** zaroor tick karein.
   - 3.12 is liye, kyunki PyTorch aur baaqi ML libraries is par sab se stable hain.
2. **Git:** https://git-scm.com/download/win
3. **VS Code:** https://code.visualstudio.com/

## Step 4: Project desktop par laayein

**Behtar tareeqa (Git + private GitHub repo):**
- Laptop par project ko GitHub ki **private** repo mein push karein, phir desktop par `git clone` karein.
- Code ka har update dono machines par asaani se sync ho jayega.

**Asaan tareeqa:** poora `PSX_Project` folder USB mein copy kar lein.
- `.venv` folder copy **na** karein. Wo har machine par naya banta hai.

**Data:** `data/raw` folder copy kar lein, ya desktop par `psx-download` dobara chala dein (takreeban 1 ghanta).

## Step 5: Environment banayein

PowerShell mein project folder ke andar ye commands chalayein:

```
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e ".[dev,ml]"
```

## Step 6: PyTorch (GPU version) install karein

1. https://pytorch.org/get-started/locally/ kholein.
2. Ye options select karein: **Stable**, **Windows**, **Pip**, **Python**, aur **CUDA** (sab se naya version jo list mein ho).
3. Jo command wahan dikhe, wo isi activated `.venv` mein chalayein.

## Step 7: Verify karein

```
python -c "import torch; print(torch.__version__); print('GPU:', torch.cuda.is_available()); print(torch.cuda.get_device_name(0))"
```

Output mein `GPU: True` aur aapke GPU ka naam aana chahiye. Agar `False` aaye to:
- Driver dobara install karein, ya
- Check karein ke PyTorch ka CUDA wala version install hua hai, CPU wala nahi.

## Step 8: Mujhe ye details bhejein

- `nvidia-smi` ka screenshot
- Step 7 ka output
- Desktop ki RAM aur CPU (Task Manager mein Performance tab se)
- Desktop roz kitne ghante available hoga

In details ke hisaab se main model ka size aur batch size set karunga, aur training mein checkpointing add karunga taake limited ghanton mein bhi kaam aage chalta rahe.

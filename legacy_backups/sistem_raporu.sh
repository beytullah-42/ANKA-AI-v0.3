#!/usr/bin/env bash

echo "=================================================="
echo "          ANKA - SISTEM DONANIM RAPORU"
echo "=================================================="

echo ""
echo "========== UBUNTU SURUMU =========="
lsb_release -a 2>/dev/null || cat /etc/os-release

echo ""
echo "========== KERNEL =========="
uname -r

echo ""
echo "========== WSL KONTROLU =========="
if grep -qi microsoft /proc/version; then
    echo "WSL ortaminda calisiyor."
    grep -i microsoft /proc/version
else
    echo "WSL tespit edilmedi."
fi

echo ""
echo "========== ISLEMCI =========="
lscpu

echo ""
echo "========== RAM =========="
free -h

echo ""
echo "========== RAM MODULLERI =========="
if command -v dmidecode >/dev/null 2>&1; then
    sudo dmidecode -t memory 2>/dev/null || echo "RAM modulu bilgileri okunamadi."
else
    echo "dmidecode kurulu degil."
fi

echo ""
echo "========== DISK ALANI =========="
df -h

echo ""
echo "========== DISKLER =========="
lsblk -o NAME,SIZE,TYPE,FSTYPE,MODEL,ROTA,MOUNTPOINTS

echo ""
echo "========== EKRAN KARTI =========="
if command -v lspci >/dev/null 2>&1; then
    lspci | grep -Ei 'vga|3d|display' || echo "Ekran karti bilgisi bulunamadi."
else
    echo "lspci kurulu degil."
fi

echo ""
echo "========== NVIDIA GPU =========="
if command -v nvidia-smi >/dev/null 2>&1; then
    nvidia-smi
else
    echo "nvidia-smi bulunamadi veya NVIDIA GPU erisimi yok."
fi

echo ""
echo "========== WSL GPU ERISIMI =========="
if [ -e /dev/dxg ]; then
    ls -l /dev/dxg
    echo "WSL GPU aygiti mevcut."
else
    echo "/dev/dxg bulunamadi."
fi

echo ""
echo "========== OLLAMA SURUMU =========="
if command -v ollama >/dev/null 2>&1; then
    ollama --version
else
    echo "Ollama bulunamadi."
fi

echo ""
echo "========== OLLAMA MODELLERI =========="
if command -v ollama >/dev/null 2>&1; then
    ollama list
else
    echo "Ollama bulunamadi."
fi

echo ""
echo "========== ANKA PROJE DOSYALARI =========="
if [ -d "$HOME/ai-assistant" ]; then
    ls -lh "$HOME/ai-assistant"
else
    echo "ai-assistant klasoru bulunamadi."
fi

echo ""
echo "=================================================="
echo "          RAPOR TAMAMLANDI"
echo "=================================================="

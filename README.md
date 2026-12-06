<div align="center">

<img src="packaging/io.github.maxdantas.Recompdragon.svg" alt="Cobra Studio Icon" width="96" />

# Recompdragon — Cobra Studio

**Configurador open-source (GUI + CLI) para o mouse Redragon Cobra M711 v3 no Linux e Windows**

[![License: MIT](https://img.shields.io/badge/License-MIT-e63946.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-3776AB.svg)](https://www.python.org/)
[![Platform: Linux | Windows](https://img.shields.io/badge/Platform-Linux%20%7C%20Windows-22c55e.svg)](#instalação)
[![Sensor: PAW3327](https://img.shields.io/badge/Sensor-PAW3327%20(12400%20DPI)-orange.svg)](PROTOCOL.md)

*Engenharia reversa completa do protocolo USB HID do Redragon Cobra M711 v3 (`2710-H`, `04d9:fc30`, `REV 0x0710`) — trazendo controle real de DPI, brilho, modos RGB, velocidade, polling rate e 5 perfis internos para o Linux.*

</div>

---

## Capturas de tela

<table>
  <tr>
    <td width="50%">
      <strong>Pointer &amp; DPI — Dark Mode</strong><br/>
      <img src="docs/screenshots/pointer-dark.png" alt="Cobra Studio - Pointer & DPI Dark Mode" />
    </td>
    <td width="50%">
      <strong>Lighting &amp; RGB — Preview ao vivo</strong><br/>
      <img src="docs/screenshots/rgb-dark.png" alt="Cobra Studio - Lighting & RGB Dark Mode" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>Onboard Profiles — 5 Perfis na memória</strong><br/>
      <img src="docs/screenshots/profiles-dark.png" alt="Cobra Studio - Onboard Profiles" />
    </td>
    <td width="50%">
      <strong>Light Mode (inspirado no OpenLogi)</strong><br/>
      <img src="docs/screenshots/pointer-light.png" alt="Cobra Studio - Light Mode" />
    </td>
  </tr>
</table>

---

## Por que este projeto existe?

O software oficial da Redragon (`RDCfg.exe`) só funciona no Windows. Além disso, utilitários antigos da comunidade feitos para o Cobra M711 original **gravam valores errados de DPI no Cobra M711 v3** porque a Redragon reutilizou o mesmo `VID:PID` (`04d9:fc30`) em revisões diferentes de hardware:

| Revisão USB (`bcdDevice`) | Modelo interno (`Config.ini`) | Sensor | Faixa de DPI |
|---|---|---|---|
| `0x0001` – `0x02FF` | `M711` (Cobra v1) | PMW3325 (`0x0CFD`) | 100 – 10.000 DPI |
| `0x0300` – `0x05FF` | `M711-FPS-1` | PMW3360 (`0x0D20`) | até 12.000 DPI |
| `0x0600` – `0x06FF` | `M711-FPS-2` | PMW3389 (`0x0D3D`) | até 16.000 DPI |
| **`0x0700` – `0x07FF`** | **`2710-H` (Cobra M711 v3)** | **PAW3327 (`0x0CFF`)** | **200 – 12.400 DPI** |

O **Recompdragon** lê automaticamente a revisão USB (`bcdDevice`) do seu mouse e aplica a tabela exata de 61 códigos do sensor **PAW3327** extraída via engenharia reversa do binário oficial (`RDCfg.exe @ 0x4BA1A0`), além de suportar também o M711 v1 (`PMW3325`).

---

## Como funciona por baixo dos panos

```
┌──────────────────────────────────────────────────────────┐
│        Cobra Studio (Qt6 GUI)  /  cobra-m711 (CLI)       │
├──────────────────────────────────────────────────────────┤
│  cobra_m711.device (Transação atômica na flash interna)  │
│    1. Unlock   → 02 F5 00                                │
│    2. Read/Wr  → F2 / F3 (endereços 0x002C..0x0469)      │
│    3. Apply    → 02 F1 02 <máscara: Perfil/DPI/LED/Poll> │
│    4. Lock     → 02 F5 01                                │
├────────────────────────────┬─────────────────────────────┤
│  Linux: libusb-1.0 (ctypes)│  Windows: hid.dll (ctypes)  │
│  Interface 2 (SET/GET_REP) │  UsagePage 0xFFA0 / U 0x01  │
│  Auto-detach só na Intf 2  │  HidD_SetFeature/GetFeature │
└────────────────────────────┴─────────────────────────────┘
```

- **Sem travar o cursor no Linux:** o mouse expõe 3 interfaces USB (`Interface 0` = cursor/cliques, `Interface 1` = teclado/macros, `Interface 2` = configuração proprietária). O backend Linux usa `libusb_set_auto_detach_kernel_driver` **exclusivamente na Interface 2**, mantendo o mouse 100% responsivo durante a leitura/gravação.
- **Persistência na memória interna:** todas as configurações (5 perfis, 5 estágios de DPI com eixos X/Y independentes, 8 efeitos RGB, brilho, velocidade e polling rate) são gravadas diretamente na memória flash do mouse — não precisa deixar nada rodando em segundo plano.
- **Zero dependências externas na CLI:** toda a comunicação USB/HID usa apenas `ctypes` + `libusb-1.0` (Linux) ou `hid.dll` (Windows). A interface gráfica **Cobra Studio** usa `PySide6` (Qt6).

Para o mapa completo de endereços de memória, pacotes hexadecimais e tabelas de sensor, leia [PROTOCOL.md](PROTOCOL.md).

---

## Recursos

- **DPI completo (PAW3327):** `200` a `6200 DPI` em passos de `100` (`mult=0`) e `6400` a `12400 DPI` em passos de `200` (`mult=1`), ativar/desativar estágios individuais e suporte a **DPI X / Y independente**.
- **8 modos RGB oficiais:** `static`, `breathing`, `wave`, `rainbow`, `reactive`, `go_without_trace`, `flash` e `off`.
- **Cor customizada, brilho (`1–3`) e velocidade (`1–8`)** com preview animado em tempo real sobre a foto real do mouse.
- **Polling rate:** `125`, `250`, `500` ou `1000 Hz` por perfil.
- **5 perfis internos** com troca instantânea e sincronização.
- **Temas Dark & Light** no Cobra Studio.

---

## Instalação

### 1. Windows (`.exe` pronto — sem instalar Python)
Baixe na aba [**Releases**](https://github.com/maxdantas/recompdragon/releases):
- **`CobraStudio-windows-x64.exe`** — Interface gráfica completa (basta dar duplo clique).
- **`cobra-m711-cli-windows-x64.exe`** — Versão leve apenas terminal/CLI.

*(Para compilar localmente no Windows: `.\packaging\windows\build-exe.ps1`)*

---

### 2. Debian / Ubuntu / Linux Mint / Pop!_OS / Zorin (`.deb`)
Baixe o arquivo `recompdragon_1.0.0_all.deb` na aba [**Releases**](https://github.com/maxdantas/recompdragon/releases) e instale com:

```bash
sudo apt install ./recompdragon_1.0.0_all.deb
# Opcional, para abrir a GUI (se ainda não estiver instalado):
sudo apt install python3-pyside6.qtwidgets || pip install --user PySide6
```

A regra `udev` (`/lib/udev/rules.d/99-redragon-cobra-m711.rules`) é instalada e recarregada automaticamente. Reconecte o mouse USB uma vez e rode `cobra-m711 gui`.

*(Para empacotar você mesmo: `bash packaging/deb/build-deb.sh`)*

---

### 3. Fedora / Nobara / Bazzite / RHEL / openSUSE (`.rpm`)
Baixe o arquivo `recompdragon-1.0.0-1.noarch.rpm` nas [**Releases**](https://github.com/maxdantas/recompdragon/releases) (ou gere localmente com `bash packaging/rpm/build-rpm.sh`) e instale:

```bash
sudo dnf install ./recompdragon-1.0.0-1*.noarch.rpm
# Para a interface gráfica Cobra Studio:
sudo dnf install python3-pyside6
```

Reconecte o mouse USB uma vez e execute `cobra-m711 gui`.

---

### 4. Arch Linux / CachyOS / EndeavourOS / Manjaro (`PKGBUILD`)
```bash
git clone https://github.com/maxdantas/recompdragon.git
cd recompdragon/packaging/arch
makepkg -si
```

---

### 5. Flatpak (Universal — qualquer distro Linux)
O manifesto completo está em [`packaging/flatpak/io.github.maxdantas.Recompdragon.yml`](packaging/flatpak/io.github.maxdantas.Recompdragon.yml).

1. **Instale a regra `udev` no host** *(necessário uma única vez, pois sandboxes Flatpak não podem gravar em `/etc/udev/rules.d`)*:
```bash
sudo install -Dm644 linux/99-redragon-cobra-m711.rules /etc/udev/rules.d/99-redragon-cobra-m711.rules
sudo udevadm control --reload-rules && sudo udevadm trigger
```
2. **Compile/instale o bundle Flatpak:**
```bash
bash packaging/flatpak/build-flatpak.sh
flatpak install --user dist/io.github.maxdantas.Recompdragon.flatpak
flatpak run io.github.maxdantas.Recompdragon
```

---

### 6. Instalador rápido genérico (qualquer Linux com Python 3)
```bash
git clone https://github.com/maxdantas/recompdragon.git
cd recompdragon
chmod +x linux/install-linux.sh
./linux/install-linux.sh
```

---

## Uso via Terminal (CLI)

```bash
# Abrir a interface gráfica Cobra Studio
cobra-m711 gui

# Ler estado completo do mouse (ou em JSON)
cobra-m711 status
cobra-m711 status --all-profiles
cobra-m711 status --json

# Configurar RGB (modos: static, breathing, wave, rainbow, reactive, go_without_trace, flash, off)
cobra-m711 rgb --mode static --color "#00e5ff" --brightness 3
cobra-m711 rgb --brightness 1                                      # altera só o brilho
cobra-m711 rgb --mode breathing --color "#e63946" --speed 6
cobra-m711 rgb --mode off

# Configurar DPI (200–12400 no PAW3327)
cobra-m711 dpi --stages 500,1000,1500,2400,3000 --active 4
cobra-m711 dpi --stage 2 --value 800 --activate
cobra-m711 dpi --stage 1 --x 1200 --y 800                          # X/Y independente
cobra-m711 dpi --stage 5 --disable

# Polling rate (125, 250, 500, 1000 Hz) e Perfis (1–5)
cobra-m711 poll-rate 1000
cobra-m711 profile 1
```

---

## Testes

```bash
python -m unittest discover -s tests -v
```

---

## Créditos & Licença

Criado e mantido por **Maxwel Dantas** ([@maxdantas](https://github.com/maxdantas)).

Distribuído sob a licença **MIT** — veja [LICENSE](LICENSE) para mais detalhes.

> *Aviso: Redragon® é marca registrada de seus respectivos proprietários. Este projeto é uma implementação independente de código aberto criada por engenharia reversa para interoperabilidade no Linux, sem afiliação oficial com a Redragon.*

"""Gera assets/logo.svg, assets/print.png e assets/demo.gif (PIL).

Desenha o teletipo: corpo verde-acinzentado, rolo e fita de papel
contínuo com furos nas bordas, carro, fita vermelha e teclas redondas.
"""
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ASSETS = os.path.join(RAIZ, "assets")
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"

FUNDO = (58, 63, 58)
PAPEL = (247, 241, 222)
TINTA = (51, 48, 42)
VERDE = (62, 74, 66)
VERDE_ESC = (42, 50, 45)
VERMELHO = (176, 65, 62)
FURO = (207, 194, 156)

LINHAS = [
    "ARA 790 · PY CLI BUILDER",
    "------------------------------",
    "uso: fotos <comando> [opcoes]",
    "",
    "comandos:",
    "  redimensionar  Redimensiona",
    "  renomear       Renomeia",
    "  info           Mostra dados",
    "",
    "OK  redimensionar praia.jpg",
    "    --largura=1024 -f jpg",
    "NOTA 97/100 · 3 comandos",
]


def fonte(tam, bold=False):
    return ImageFont.truetype(MONO_B if bold else MONO, tam)


def desenhar(n_linhas, largura=1200, altura=800):
    img = Image.new("RGB", (largura, altura), FUNDO)
    d = ImageDraw.Draw(img)
    # rolo de papel no topo
    d.rounded_rectangle([300, 28, 900, 84], 28, fill=(232, 223, 198))
    for x in range(330, 900, 44):
        d.line([x, 32, x, 80], fill=(205, 192, 155), width=3)
    d.ellipse([282, 28, 338, 84], fill=(214, 200, 162), outline=(160, 146, 108), width=3)
    d.ellipse([862, 28, 918, 84], fill=(214, 200, 162), outline=(160, 146, 108), width=3)
    # fita de papel contínuo
    d.rectangle([270, 70, 930, 600], fill=PAPEL)
    for y in range(92, 600, 40):
        for x in (300, 900):
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=FUNDO, outline=FURO, width=3)
    d.line([332, 80, 332, 596], fill=(184, 171, 132), width=2)
    d.line([868, 80, 868, 596], fill=(184, 171, 132), width=2)
    # texto impresso
    y = 108
    for i, linha in enumerate(LINHAS[:n_linhas]):
        cor = VERMELHO if linha.startswith("NOTA") else TINTA
        d.text((366, y), linha, font=fonte(25, bold=(i == 0)), fill=cor)
        y += 38
    # corpo do teletipo
    d.rounded_rectangle([170, 560, 1030, 772], 26, fill=VERDE)
    d.rounded_rectangle([170, 560, 1030, 596], 18, fill=VERDE_ESC)
    # carro sobre a fita
    cx = 330 + int(430 * min(n_linhas, len(LINHAS)) / len(LINHAS))
    d.rounded_rectangle([cx, 532, cx + 92, 592], 10, fill=(23, 26, 21))
    d.rectangle([cx + 38, 586, cx + 54, 606], fill=VERMELHO)
    # teclas redondas
    for linha_t, teclas in enumerate(("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")):
        for j, tecla in enumerate(teclas):
            x = 252 + j * 62 + linha_t * 32
            y = 622 + linha_t * 50
            d.ellipse([x, y, x + 48, y + 42], fill=(240, 234, 214),
                      outline=(30, 34, 30), width=3)
            d.text((x + 17, y + 10), tecla, font=fonte(20, bold=True), fill=TINTA)
    d.rounded_rectangle([880, 630, 1000, 688], 29, fill=VERMELHO)
    d.text((898, 648), "IMPRIMIR", font=fonte(17, bold=True), fill=(255, 255, 255))
    return img


def main():
    os.makedirs(ASSETS, exist_ok=True)
    desenhar(len(LINHAS)).save(os.path.join(ASSETS, "print.png"))
    quadros = [desenhar(n, 900, 600) for n in range(1, len(LINHAS) + 1)]
    quadros += [quadros[-1]] * 4
    quadros[0].save(os.path.join(ASSETS, "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=420, loop=0)
    logo = """<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 240 240">
<rect width="240" height="240" rx="36" fill="#3a3f3a"/>
<rect x="62" y="18" width="116" height="128" fill="#f7f1de"/>
<circle cx="76" cy="42" r="5" fill="#3a3f3a"/><circle cx="76" cy="78" r="5" fill="#3a3f3a"/>
<circle cx="76" cy="114" r="5" fill="#3a3f3a"/><circle cx="164" cy="42" r="5" fill="#3a3f3a"/>
<circle cx="164" cy="78" r="5" fill="#3a3f3a"/><circle cx="164" cy="114" r="5" fill="#3a3f3a"/>
<text x="120" y="72" font-family="monospace" font-size="30" font-weight="bold" fill="#33302a" text-anchor="middle">790</text>
<line x1="92" y1="88" x2="148" y2="88" stroke="#b0413e" stroke-width="4"/>
<text x="120" y="118" font-family="monospace" font-size="17" fill="#33302a" text-anchor="middle">--help</text>
<rect x="34" y="138" width="172" height="74" rx="16" fill="#3e4a42"/>
<circle cx="72" cy="168" r="13" fill="#f0ead6"/><circle cx="108" cy="168" r="13" fill="#f0ead6"/>
<circle cx="144" cy="168" r="13" fill="#f0ead6"/><circle cx="180" cy="168" r="13" fill="#b0413e"/>
<rect x="66" y="192" width="108" height="12" rx="6" fill="#f0ead6"/>
</svg>
"""
    with open(os.path.join(ASSETS, "logo.svg"), "w", encoding="utf-8") as f:
        f.write(logo)
    print("assets gerados em", ASSETS)


if __name__ == "__main__":
    main()

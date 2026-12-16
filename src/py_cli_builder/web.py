"""Página do ARA 790: um teletipo com papel contínuo.

A spec é digitada na fita de papel (furos nas bordas, rolo no topo),
a tecla IMPRIMIR faz o carro correr e a saída sai impressa embaixo,
como telegrama. Sem CDN, sem rede externa.
"""
import json

from .core import SPEC_DEMO


def pagina_html():
    spec = json.dumps(SPEC_DEMO, ensure_ascii=False, indent=2)
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 790 — Py CLI Builder</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#3a3f3a;font-family:ui-monospace,Menlo,Consolas,monospace;color:#33302a}}
.mesa{{max-width:880px;margin:0 auto;padding:26px 16px 60px}}
.rolo{{height:34px;margin:0 70px;background:repeating-linear-gradient(90deg,#e8dfc6 0 26px,#ded2b2 26px 28px);
border-radius:17px;box-shadow:inset 0 -8px 12px rgba(0,0,0,.25),0 4px 8px rgba(0,0,0,.4)}}
.papel{{position:relative;background:#f7f1de;margin:-6px 46px 0;padding:26px 64px 30px;
box-shadow:0 10px 24px rgba(0,0,0,.45)}}
.papel::before,.papel::after{{content:"";position:absolute;top:0;bottom:0;width:34px;
background-image:radial-gradient(circle at 17px 17px,#3a3f3a 6px,#cfc29c 7px,transparent 8px);
background-size:34px 34px;background-repeat:repeat-y}}
.papel::before{{left:0;border-right:1px dashed #b8ab84}}
.papel::after{{right:0;border-left:1px dashed #b8ab84}}
h1{{font-size:21px;letter-spacing:3px;margin:0;text-transform:uppercase}}
.sub{{font-size:13px;color:#6b6455;margin:4px 0 0}}
.fita-vermelha{{height:3px;background:#b0413e;margin:14px 0}}
label{{font-size:12px;letter-spacing:2px;text-transform:uppercase;color:#6b6455}}
textarea,input[type=text]{{width:100%;background:transparent;border:none;outline:none;resize:vertical;
font:inherit;font-size:13.5px;line-height:1.55;color:#2b2924;
background-image:repeating-linear-gradient(transparent 0 20px,rgba(120,110,80,.18) 20px 21px)}}
textarea{{min-height:300px}}
input[type=text]{{border-bottom:2px solid #33302a;padding:6px 2px;margin:6px 0 16px}}
.corpo{{background:linear-gradient(#4c554e,#39413b);margin:0 10px;border-radius:14px 14px 22px 22px;
padding:20px 34px 26px;box-shadow:0 14px 28px rgba(0,0,0,.5),inset 0 2px 0 rgba(255,255,255,.18)}}
.carro{{height:16px;background:#22261f;border-radius:8px;position:relative;margin-bottom:18px}}
.carro::after{{content:"";position:absolute;top:-7px;left:12%;width:44px;height:30px;background:#171a15;
border-radius:6px;transition:left .9s steps(24)}}
.corpo.imprimindo .carro::after{{left:78%}}
.teclas{{display:flex;gap:10px;flex-wrap:wrap;align-items:center}}
button{{font:inherit;cursor:pointer;border:none;border-radius:50%;width:64px;height:64px;
background:radial-gradient(circle at 38% 32%,#fdfaf0,#d9d2ba 70%);color:#33302a;font-size:10px;
letter-spacing:1px;box-shadow:0 5px 0 #22261f,0 8px 12px rgba(0,0,0,.45)}}
button:active{{transform:translateY(4px);box-shadow:0 1px 0 #22261f}}
button.grande{{width:auto;border-radius:32px;padding:0 26px;background:radial-gradient(circle at 38% 32%,#e8a09c,#b0413e 75%);color:#fff;font-size:13px}}
.placa{{margin-left:auto;color:#cfd4c8;font-size:12px;letter-spacing:2px;text-align:right}}
.saida{{white-space:pre-wrap;font-size:13.5px;line-height:1.6;min-height:60px}}
.erro{{color:#b0413e}}
.nota{{font-size:15px}}
@media(max-width:640px){{.papel{{margin:-6px 4px 0;padding:20px 46px}}.rolo{{margin:0 26px}}}}
</style></head><body>
<div class="mesa">
  <div class="rolo" aria-hidden="true"></div>
  <main class="papel">
    <h1>ARA 790 · Py CLI Builder</h1>
    <p class="sub">CLIs bonitas e testáveis, impressas no teletipo. Nada sai da máquina.</p>
    <div class="fita-vermelha"></div>
    <label for="spec">spec JSON da CLI</label>
    <textarea id="spec" spellcheck="false">{spec}</textarea>
    <label for="inv">invocação para testar (opcional)</label>
    <input type="text" id="inv" value="redimensionar praia.jpg --largura=1024 -f jpg --forcar">
    <div class="fita-vermelha"></div>
    <div class="saida" id="saida">aperte IMPRIMIR e o teletipo valida a spec,
gera a ajuda e o esqueleto argparse.</div>
  </main>
  <section class="corpo" id="corpo">
    <div class="carro" aria-hidden="true"></div>
    <div class="teclas">
      <button class="grande" id="imprimir">IMPRIMIR</button>
      <button id="demo">DEMO</button>
      <button id="limpar">LIMPAR</button>
      <div class="placa">TELETIPO ARA-790<br>127.0.0.1:7900</div>
    </div>
  </section>
</div>
<script>
const saida=document.getElementById('saida'),corpo=document.getElementById('corpo');
function mostrar(rel){{
  let t='';
  if(rel.erros&&rel.erros.length)t+='ERROS DA SPEC:\\n'+rel.erros.map(e=>'  - '+e).join('\\n')+'\\n\\n';
  const m=rel.metricas||{{}};
  t+='NOTA '+m.nota+'/100 · '+m.comandos+' comandos · '+m.flags+' flags · '+m.argumentos+' argumentos\\n\\n';
  t+=rel.ajuda+'\\n';
  if(rel.invocacao){{
    const inv=rel.invocacao;
    t+='INVOCAÇÃO '+(inv.ok?'OK':'COM ERRO')+': '+JSON.stringify(inv.posicionais)+' '+JSON.stringify(inv.valores)+'\\n';
    if(inv.erros.length)t+=inv.erros.map(e=>'  - '+e).join('\\n')+'\\n';
    t+='\\n';
  }}
  if(rel.esqueleto)t+='ESQUELETO PYTHON:\\n'+rel.esqueleto;
  saida.textContent=t;
}}
async function imprimir(){{
  corpo.classList.add('imprimindo');
  try{{
    const r=await fetch('/api/gerar',{{method:'POST',headers:{{'Content-Type':'application/json'}},
      body:JSON.stringify({{spec_texto:document.getElementById('spec').value,
        invocacao:document.getElementById('inv').value}})}});
    const rel=await r.json();
    if(!r.ok)throw new Error(rel.erro||r.status);
    mostrar(rel);
  }}catch(e){{saida.innerHTML='<span class="erro">o teletipo engasgou: '+e.message+'</span>';}}
  setTimeout(()=>corpo.classList.remove('imprimindo'),1000);
}}
document.getElementById('imprimir').onclick=imprimir;
document.getElementById('demo').onclick=async()=>{{mostrar(await (await fetch('/api/demo')).json());}};
document.getElementById('limpar').onclick=()=>{{saida.textContent='';}};
</script></body></html>
"""

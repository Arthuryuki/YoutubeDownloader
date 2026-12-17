<p align="center">
  <img src="assets/icone.png" alt="Ícone do Youtube Downloader" width="96">
</p>

<h1 align="center">Youtube Downloader</h1>

<p align="center">
  Programa com interface gráfica para baixar vídeos do YouTube em MP4, de 480p até 4K.<br>
  É só escolher a pasta e a resolução, colar o link e clicar em <b>Download</b>.
</p>

<p align="center">
  <img src="assets/tela.png" alt="Tela do Youtube Downloader" width="486">
</p>

## Funcionalidades

- Resoluções: Máxima (até 4K), 1080p, 720p e 480p
- Barra de progresso, sem travar a janela durante o download
- Mensagens de erro claras (link inválido, vídeo privado, sem internet...)
- Salva por padrão na pasta Downloads

Usa o [yt-dlp](https://github.com/yt-dlp/yt-dlp) para baixar, o ffmpeg para juntar vídeo e áudio
e o Deno para decifrar o YouTube. Tudo vai embutido no `.exe`.

## Rodando pelo código

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python YoutubeDownload.py
```

## Gerando o executável

Veja [Compilar.txt](Compilar.txt).

> Se um dia os downloads pararem de funcionar, normalmente basta atualizar o yt-dlp
> (`.venv\Scripts\pip install -U "yt-dlp[default]"`) e gerar o `.exe` de novo.

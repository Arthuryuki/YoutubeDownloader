"""YouTube Downloader - interface Tkinter usando yt-dlp."""

import os
import queue
import shutil
import sys
import tempfile
import threading
import time
import types
from pathlib import Path


def corrigir_tcl_no_venv():
    """Bug do Python 3.13.0: dentro de um venv o Tkinter não acha o Tcl/Tk.
    Aponta para a pasta tcl da instalação principal do Python."""
    if getattr(sys, "frozen", False) or "TCL_LIBRARY" in os.environ:
        return
    tcl = Path(sys.base_prefix) / "tcl"
    for var, pasta in (("TCL_LIBRARY", "tcl8.6"), ("TK_LIBRARY", "tk8.6")):
        if (tcl / pasta / "init.tcl").exists() or (tcl / pasta / "tk.tcl").exists():
            os.environ[var] = str(tcl / pasta)


corrigir_tcl_no_venv()

from tkinter import (  # noqa: E402  (precisa vir depois da correção acima)
    DISABLED, NORMAL, Button, Entry, Frame, Label, PhotoImage, StringVar, Tk,
    filedialog, messagebox, ttk,
)

import yt_dlp
import yt_dlp.postprocessor.ffmpeg
from yt_dlp.utils import DownloadError


def _com_retentativas(funcao):
    """No Windows, logo após o ffmpeg gerar o vídeo, o Explorer (miniatura) ou o
    antivírus podem bloquear o arquivo por alguns segundos. Tenta de novo em vez de
    falhar e deixar os arquivos .temp/.f###. para trás."""
    def tentar(origem, destino):
        for tentativa in range(30):
            try:
                return funcao(origem, destino)
            except PermissionError:
                if tentativa == 29:
                    raise
                time.sleep(0.5)
    return tentar


class _OsComRetentativas(types.ModuleType):
    rename = staticmethod(_com_retentativas(os.rename))
    replace = staticmethod(_com_retentativas(os.replace))

    def __getattr__(self, nome):
        return getattr(os, nome)


# O yt-dlp renomeia o resultado da junção com um único os.rename, sem retentativas.
yt_dlp.postprocessor.ffmpeg.os = _OsComRetentativas("os")

# Resolução escolhida -> altura máxima do vídeo (None = melhor disponível)
RESOLUCOES = {
    "Máxima": None,
    "1080p": 1080,
    "720p": 720,
    "480p": 480,
}


def caminho_recurso(relativo):
    """Caminho de um arquivo do projeto, funcionando também dentro do .exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relativo)


def localizar_ffmpeg():
    """No .exe o ffmpeg vai embutido em bin/; rodando o .py, vem do imageio-ffmpeg."""
    embutido = sorted(Path(caminho_recurso("bin")).glob("ffmpeg*.exe"))
    if embutido:
        return str(embutido[0])
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def localizar_deno():
    """Deno é o runtime JavaScript que o yt-dlp usa para decifrar o YouTube."""
    embutido = caminho_recurso(os.path.join("bin", "deno.exe"))
    if os.path.isfile(embutido):
        return embutido
    try:
        import deno
        return deno.find_deno_bin()
    except (ImportError, FileNotFoundError):
        return None  # yt-dlp ainda tenta achar um deno instalado no sistema


def pasta_padrao():
    downloads = Path.home() / "Downloads"
    return str(downloads if downloads.is_dir() else Path.home())


class LoggerSilencioso:
    """O .exe não tem console; os erros chegam à interface pela exceção DownloadError."""

    def debug(self, msg):
        pass

    info = warning = error = debug


def opcoes_ytdlp(pasta, pasta_trabalho, altura, ao_progredir, ao_processar):
    # Prioriza a resolução pedida e depois H.264/M4A, que tocam em qualquer player.
    resolucao = f"res:{altura}" if altura else "res"
    opcoes = {
        "format": "bv*+ba/b",
        "format_sort": [resolucao, "vcodec:h264", "ext:mp4:m4a"],
        "merge_output_format": "mp4",
        # Partes (.f###, .temp) ficam na pasta de trabalho; só o .mp4 final vai para a pasta escolhida.
        "paths": {"home": pasta, "temp": pasta_trabalho},
        "outtmpl": "%(title)s.%(ext)s",
        "windowsfilenames": True,
        "noplaylist": True,
        "ffmpeg_location": localizar_ffmpeg(),
        "progress_hooks": [ao_progredir],
        "postprocessor_hooks": [ao_processar],
        "logger": LoggerSilencioso(),
        "noprogress": True,
    }
    deno = localizar_deno()
    if deno:
        opcoes["js_runtimes"] = {"deno": {"path": deno}}
    return opcoes


def mensagem_de_erro(erro):
    texto = str(erro)
    if "is not a valid URL" in texto or "Unsupported URL" in texto:
        return "Esse link não é válido. Copie o endereço completo do vídeo."
    if "unavailable" in texto.lower() or "Private video" in texto:
        return "Esse vídeo está indisponível ou é privado."
    if "Sign in to confirm your age" in texto:
        return "Esse vídeo tem restrição de idade e não pode ser baixado sem login."
    if "getaddrinfo" in texto or "Failed to resolve" in texto or "timed out" in texto:
        return "Não foi possível conectar. Verifique sua internet."
    if "Permission denied" in texto:
        return "Sem permissão para salvar nessa pasta. Escolha outra."
    return f"Não foi possível baixar o vídeo.\n\nDetalhes: {texto.removeprefix('ERROR: ')}"


class App:
    def __init__(self, janela):
        self.janela = janela
        self.eventos = queue.Queue()
        self.baixando = False

        janela.title("Youtube Download")
        janela.resizable(False, False)
        janela.iconbitmap(default=caminho_recurso("YouCa.ico"))

        corpo = Frame(janela, padx=30, pady=15)
        corpo.pack()

        self.logo = PhotoImage(file=caminho_recurso(os.path.join("assets", "yt.png"))).subsample(5, 5)
        Label(corpo, image=self.logo).pack(pady=(0, 5))
        Label(corpo, font="Verdana 9", fg="gray30", justify="center", wraplength=430,
              text="Baixe vídeos do YouTube em MP4, de 480p até 4K.\n"
                   "Escolha a pasta e a resolução, cole o link e clique em Download.").pack(pady=(0, 12))

        # Pasta de destino
        Label(corpo, text="Pasta de Destino:", font="Verdana 15").pack()
        self.pasta = StringVar(value=pasta_padrao())
        Label(corpo, textvariable=self.pasta, font="Verdana 9", fg="gray25").pack()
        self.botao_pasta = Button(corpo, bg="dark blue", fg="white", font="Verdana 12 bold",
                                  text="Selecionar Pasta", command=self.escolher_pasta)
        self.botao_pasta.pack(pady=(5, 15))

        # Resolução
        linha = Frame(corpo)
        linha.pack(pady=(0, 15))
        Label(linha, text="Resolução:", font="Verdana").pack(side="left", padx=(0, 8))
        self.resolucao = StringVar(value="Máxima")
        self.botoes_resolucao = []
        for nome in RESOLUCOES:
            botao = ttk.Radiobutton(linha, text=nome, value=nome, variable=self.resolucao)
            botao.pack(side="left", padx=3)
            self.botoes_resolucao.append(botao)

        # Link
        Label(corpo, text="Link do Vídeo para Baixar!", font="Verdana 15").pack()
        self.link = Entry(corpo, width=70)
        self.link.pack(pady=5)
        self.link.bind("<Return>", lambda _: self.iniciar_download())

        self.botao_download = Button(corpo, bg="red", fg="white", font="Verdana 12 bold",
                                     text="Download", command=self.iniciar_download)
        self.botao_download.pack(pady=5)

        # Progresso
        self.barra = ttk.Progressbar(corpo, length=420, maximum=100)
        self.barra.pack(pady=(10, 2))
        self.status = StringVar(value="")
        Label(corpo, textvariable=self.status, font="Verdana 9").pack()


        self.link.focus_set()

    # ---------- ações da interface ----------

    def escolher_pasta(self):
        pasta = filedialog.askdirectory(parent=self.janela, initialdir=self.pasta.get())
        if not pasta:
            return  # cancelou: mantém a pasta atual
        if os.path.splitdrive(pasta)[1] in ("/", "\\"):
            messagebox.showwarning("Pasta não permitida",
                                   "Não é permitido salvar os arquivos na raiz do disco.")
            return
        self.pasta.set(os.path.normpath(pasta))

    def iniciar_download(self):
        if self.baixando:
            return
        url = self.link.get().strip()
        if not url:
            messagebox.showwarning("Link vazio", "Insira o link do vídeo.")
            return
        if not os.path.isdir(self.pasta.get()):
            messagebox.showwarning("Pasta inválida", "A pasta de destino não existe. Escolha outra.")
            return

        self.definir_baixando(True)
        self.barra["value"] = 0
        self.status.set("Buscando informações do vídeo...")
        altura = RESOLUCOES[self.resolucao.get()]
        threading.Thread(target=self.baixar, args=(url, self.pasta.get(), altura), daemon=True).start()
        self.janela.after(100, self.processar_eventos)

    def definir_baixando(self, ativo):
        self.baixando = ativo
        estado = DISABLED if ativo else NORMAL
        for widget in (self.botao_download, self.botao_pasta, self.link):
            widget["state"] = estado
        for botao in self.botoes_resolucao:
            botao["state"] = estado
        self.janela.title("Baixando..." if ativo else "Youtube Download")

    # ---------- download (roda em outra thread) ----------

    def baixar(self, url, pasta, altura):
        arquivos = []  # um arquivo por etapa: 1º vídeo, 2º áudio

        def ao_progredir(d):
            if d["status"] == "downloading":
                if d.get("filename") not in arquivos:
                    arquivos.append(d.get("filename"))
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                pct = d.get("downloaded_bytes", 0) / total * 100 if total else 0
                self.eventos.put(("progresso", pct, len(arquivos)))

        def ao_processar(d):
            if d["status"] == "started" and d.get("postprocessor") == "Merger":
                self.eventos.put(("status", "Juntando vídeo e áudio..."))

        pasta_trabalho = tempfile.mkdtemp(prefix="YoutubeDownload_")
        try:
            opcoes = opcoes_ytdlp(pasta, pasta_trabalho, altura, ao_progredir, ao_processar)
            with yt_dlp.YoutubeDL(opcoes) as ydl:
                info = ydl.extract_info(url, download=True)
            self.eventos.put(("fim", info.get("title", "vídeo")))
        except DownloadError as erro:
            self.eventos.put(("erro", mensagem_de_erro(erro)))
        except Exception as erro:  # erro inesperado: mostra em vez de travar a janela
            self.eventos.put(("erro", mensagem_de_erro(erro)))
        finally:
            # Apaga partes que sobraram (download cancelado, erro, etc.)
            shutil.rmtree(pasta_trabalho, ignore_errors=True)

    # ---------- comunicação thread -> interface ----------

    def processar_eventos(self):
        try:
            while True:
                evento = self.eventos.get_nowait()
                tipo = evento[0]
                if tipo == "progresso":
                    _, pct, num = evento
                    self.barra["value"] = pct
                    parte = "vídeo" if num == 1 else "áudio"
                    self.status.set(f"Baixando {parte}... {pct:.0f}%")
                elif tipo == "status":
                    self.status.set(evento[1])
                elif tipo == "fim":
                    self.barra["value"] = 100
                    self.status.set("Download completo!")
                    self.definir_baixando(False)
                    self.link.delete(0, "end")
                    messagebox.showinfo("Download Completo!", f"\"{evento[1]}\" foi salvo em:\n{self.pasta.get()}")
                    return
                elif tipo == "erro":
                    self.barra["value"] = 0
                    self.status.set("")
                    self.definir_baixando(False)
                    messagebox.showerror("Erro no download", evento[1])
                    return
        except queue.Empty:
            pass
        self.janela.after(100, self.processar_eventos)


if __name__ == "__main__":
    raiz = Tk()
    App(raiz)
    raiz.mainloop()

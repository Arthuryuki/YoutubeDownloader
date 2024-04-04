from tkinter import *
from tkinter import filedialog
from moviepy import *
from moviepy.editor import VideoFileClip 
from pytube import YouTube
from pkg_resources import resource_filename
import shutil
import pyautogui


def local_de_salvar():
    directory_root = Tk()
    directory_root.withdraw()
    path = filedialog.askdirectory()
    localsav.config(text=path)
    if path == '':
        return local_de_salvar()
    if path.upper() == "C:/":
        pyautogui.alert("Não é permitido salvar os arquivos neste diretório.")
        return local_de_salvar()
    else:
        botao["state"] = NORMAL
        return path.replace('/', '\\')

def qualidade_resolucao(qr):
    if qr == 1:
        resolucao1["state"] = DISABLED
        resolucao2["state"] = NORMAL
        resolucao3["state"] = NORMAL
    elif qr == 2:
        resolucao2["state"] = DISABLED
        resolucao1["state"] = NORMAL
        resolucao3["state"] = NORMAL
    elif qr == 3:
        resolucao3["state"] = DISABLED
        resolucao2["state"] = NORMAL
        resolucao1["state"] = NORMAL


def download_file():
    arquivo = link_espaco.get()
    user_path = localsav.cget("text")
    if arquivo == "":
        pyautogui.alert("Insira um link válido")
    elif resolucao2["state"] == DISABLED:
        screen.title("Baixando.....")
        yt = YouTube(arquivo)
        mp4_video = yt.streams.filter(res="720p").first().download()
        video = VideoFileClip(mp4_video)
        video.close()
        directory = user_path + "\\" + mp4_video.split("\\")[-1]
        shutil.move(mp4_video, directory)
        screen.title("Download Completo!")
        pyautogui.alert("Download Completo!")
    elif resolucao3["state"] == DISABLED:
        screen.title("Baixando.....")
        yt = YouTube(arquivo)
        mp4_video = yt.streams.filter(res="480p").first().download()
        video = VideoFileClip(mp4_video)
        video.close()
        directory = user_path + "\\" + mp4_video.split("\\")[-1]
        shutil.move(mp4_video, directory)
        screen.title("Download Completo!")
        pyautogui.alert("Download Completo!")
    else:
        screen.title("Baixando.....")
        yt = YouTube(arquivo)
        mp4_video = yt.streams.get_highest_resolution().download()
        video = VideoFileClip(mp4_video)
        video.close()
        directory = user_path + "\\" + mp4_video.split("\\")[-1]
        shutil.move(mp4_video, directory)
        screen.title("Download Completo!")
        pyautogui.alert("Download Completo!")





screen = Tk()
screen.title("Youtube Download")
canvas = Canvas(screen, width=500, height=400)
canvas.pack()


logo = PhotoImage(file="assets/yt.png")
logo = logo.subsample(5, 5)
canvas.create_image(250,80, image=logo)

localsav = Label(screen, text ="Selecione a Pasta de Destino:", font="Verdana 15")
savebtn = Button(screen, bg="dark blue",fg="white",font="Verdana 12 bold", text="Selecionar Pasta", command=local_de_salvar)

link_espaco = Entry(screen, width=70)
link_rotulo = Label(screen, text="Link do Vídeo para Baixar!", font="Verdana 15")
botao = Button(screen, bg="red", fg="white",font="Verdana 12 bold", text="Download", state="disabled",command=download_file)

label_resolucao = Label(screen, text = "Resolução: ", font = "Verdana")
resolucao1 = Button(screen, text = "Máxima", state = "disabled", command = lambda:qualidade_resolucao(1))
resolucao2 = Button(screen, text = "720p", state = "normal",command = lambda:qualidade_resolucao(2))
resolucao3 = Button(screen, text = "480p", state = "normal",command = lambda:qualidade_resolucao(3))

assinatura = Label(text = "Criado por Arthur Marinho para GNC", font = "Verdana 8")

canvas.create_window(250, 150, window = localsav)
canvas.create_window(250, 185, window = savebtn)
canvas.create_window(140, 240, window = label_resolucao)
canvas.create_window(220, 240, window = resolucao1)
canvas.create_window(270, 240, window = resolucao2)
canvas.create_window(310, 240, window = resolucao3)
canvas.create_window(250, 280, window = link_rotulo)
canvas.create_window(250, 310, window = link_espaco)
canvas.create_window(250, 340, window = botao)
canvas.create_window(110, 390, window = assinatura)


screen.mainloop()
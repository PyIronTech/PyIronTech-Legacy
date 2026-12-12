
from tkinter import*

root = Tk()
root.geometry("400x300")
root.title("main")

def topwin():
    top = Toplevel()
    top.geometry("100x100")
    top.title("Top Window")

    l2 = Label(top, text="This is a top window")
    l2.pack()

    top.mainloop()

l = Label(root, text="Click here to open another window")
btn  = Button(root, text="Open Top Window", command=topwin)

l.pack()
btn.pack()

root.mainloop()
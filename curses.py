
from tkinter import*
from datetime import date

root = Tk()
root.title('Getting Started with widgets')
root.geometry('400x300')

lbl = Label(text = 'Hey there!', fg = 'blue', bg = 'lightgray', height = 2, width = 1, font = ('Arial', 18))

name_lbl = Label(text = 'Enter your name: ')
name_entry = Entry()

def display():
    name = name_entry.get()

    global message
    message = "Welcome to BLOXCY! \n" + name + "!" + "\n" + "Today is " + "5 : 12 am"
    greet = "Hello " + name + "!\n'"
    text_box.insert(END, greet)
    text_box.insert(END, message)

text_box = Text(height=3)

btn = Button(text="Begin!", command=display, height = 1, bg = 'lightblue', fg = 'white')

lbl.pack()
name_lbl.pack()
name_entry.pack()
btn.pack()
text_box.pack()

root.mainloop()
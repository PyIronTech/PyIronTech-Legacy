from tkinter import*

root = Tk()
root.title("Login App")
root.geometry("400x400")

frame = Frame(master=root, height=200, width=200, bg='white')

lbl1 = Label(frame, text="Full name", bg = 'gray', fg = 'white', width=12 )
lbl2 = Label(frame, text = "Email Id", bg = 'gray', fg = 'white', width=12)
lbl3 = Label(frame, text = "Password", bg = 'gray', fg = 'white', width=12)

name_entry = Entry(frame, width=20)
email_entry = Entry(frame, width=20)
pass_entry = Entry(frame, width=20)

def display():
    name = name_entry.get()
    greet = "hey " + name
    message = "\nCongratulations on your new account!"
    textbox.insert(END, greet)
    textbox.insert(END, message)

textbox = Text(bg='white', fg = 'black', width=30, height=5)

btn = Button(text = "Create Account", command=display, bg="red")

frame.place(x=20,y=0)
lbl1.place(x=20, y=20)
lbl2.place(x=20, y=50)
lbl3.place(x=20, y=80)
name_entry.place(x=150, y=20)
email_entry.place(x=150, y=50)
pass_entry.place(x=150, y=80)
btn.place(x=150, y=120)
textbox.place(x=20, y=160)

root.mainloop()
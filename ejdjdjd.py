import tkinter as tk


# function to convert inches to cm
def convert():
    inches = entry.get()              # get input from box
    cm = float(inches) * 2.54         # convert
    result_label.config(text=str(cm)) # show result

# create window
window = tk.Tk()
window.title("Inches to CM")

# input label
label = tk.Label(window, text="Enter inches:")
label.pack()

# input box
entry = tk.Entry(window)
entry.pack()

# button
button = tk.Button(window, text="Convert", command=convert)
button.pack()

# result label
result_label = tk.Label(window, text="")
result_label.pack()

# run the app
window.mainloop()
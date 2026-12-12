import turtle
import time

# Setup screen
screen = turtle.Screen()
screen.bgcolor("white")
screen.title("Stickman Talk Movie")

# Create turtle for drawing
pen = turtle.Turtle()
pen.hideturtle()
pen.speed(0)

def draw_stickman(x, y, arm_up=False):
    # Head
    pen.penup()
    pen.goto(x, y)
    pen.pendown()
    pen.circle(10)

    # Body
    pen.penup()
    pen.goto(x, y-10)
    pen.pendown()
    pen.goto(x, y-40)

    # Legs
    pen.goto(x-10, y-60)
    pen.penup()
    pen.goto(x, y-40)
    pen.pendown()
    pen.goto(x+10, y-60)

    # Arms
    pen.penup()
    pen.goto(x, y-20)
    pen.pendown()
    if arm_up:
        pen.goto(x+15, y-10)  # waving arm
    else:
        pen.goto(x+15, y-20)
    pen.penup()
    pen.goto(x, y-20)
    pen.pendown()
    pen.goto(x-15, y-20)

# Draw frames
for i in range(3):  # waving animation
    pen.clear()
    draw_stickman(-50, 0, arm_up=(i%2==0))  # left stickman waving
    draw_stickman(50, 0)                     # right stickman
    if i == 1:
        # Speech bubble
        pen.penup()
        pen.goto(-70, 20)
        pen.pendown()
        pen.write("Hi!", font=("Arial", 16, "bold"))
    time.sleep(0.5)

# Keep window open
turtle.done()
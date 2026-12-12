import random


class fruits:
    def __init__(self):

        self.fruits={'apple':'red','banana':'yellow','grapes':'green'}
    
    def quiz(self):
        while(True):

            fruit, color = random.choice(list(self.fruits.items()))
            user_answer = input(f"What is the color of a {fruit}? ")
            if (user_answer.lower() == color):
                print("Correct!")
            else:
                print(f"Wrong! The color of a {fruit} is {color}.")
            play_again = input("Do you want to play again? (yes/no) ")
            if play_again.lower() != 'yes':
                print("Thanks for playing!")
                break
fq = fruits()
fq.quiz()
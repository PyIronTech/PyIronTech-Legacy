from abc import ABC, abstractmethod
class Animal(ABC):
    def move(self):
        pass

class Human(Animal):
    def move(self):
        print("I can walk and run")

class Snake(Animal):
    def move(self):
        print("I can crawl")

class Dog(Animal):
    def move(self):
        print("I can walk and run")

def lion(Animal):
    print("Lion is a wild animal")
    Animal.move()

if __name__ == "__main__":
    human = Human()
    snake = Snake()
    dog = Dog()

    lion(human)
    lion(snake)
    lion(dog)
    
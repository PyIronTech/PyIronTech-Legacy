# Reverse a string word by word

def reverse_words(text):
    words = text.split()        # Split sentence into words
    reversed_words = words[::-1]  # Reverse the list of words
    return " ".join(reversed_words)  # Join words back into a string

# Example usage
sentence = "Python is fun to learn"
result = reverse_words(sentence)

print("Original:", sentence)
print("Reversed word order:", result)
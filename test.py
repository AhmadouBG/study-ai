import ollama

response = ollama.chat(model='llama3', messages=[
  {
    'role': 'user',
    'content': 'Pourquoi le ciel est bleu ?',
  },
])
print(response['message']['content'])

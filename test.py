import ollama


client = ollama.Client()

response = client.generate(model='llama2', prompt='Pourquoi le ciel est bleu ? repond en français')
print("Response:")
print(response.response)

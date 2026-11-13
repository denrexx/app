import requests

url = "http://127.0.0.1:5000"

def show(r):
    print(r.request.method, r.url, r.status_code, r.text)

show(requests.get(url + "/"))
r = requests.post(url + "/notes", json={"author": "Иван", "text": "Привет"})
show(r)
i = r.json()["id"]
r = requests.post(url + "/notes", json={"author": "Анна", "text": "Учеба"})
show(r)
j = r.json()["id"]
show(requests.post(url + "/notes", json={"text": "Нет автора"}))

show(requests.get(url + f"/notes/{i}"))
show(requests.put(url + f"/notes/{i}", json={"author": "Иван", "text": "Новый текст"}))
show(requests.put(url + f"/notes/{i}", json={"text": "Нет автора"}))
show(requests.patch(url + f"/notes/{i}", json={"text": "Исправленный текст"}))
show(requests.patch(url + f"/notes/{i}", json={"author": "Иван"}))
show(requests.post(url + f"/notes/{i}/like"))

for p in ({}, {"author": "Иван", "sort": "likes", "order": "desc", "limit": 1, "offset": 0},
          {"limit": "abc"}, {"offset": -1}, {"sort": "text"}, {"order": "up"}):
    show(requests.get(url + "/notes", params=p))

show(requests.get(url + "/authors"))
show(requests.delete(url + f"/notes/{j}"))
show(requests.get(url + f"/notes/{j}"))
show(requests.put(url + f"/notes/{j}", json={"author": "Анна", "text": "Текст"}))
show(requests.patch(url + f"/notes/{j}", json={"text": "Текст"}))
show(requests.post(url + f"/notes/{j}/like"))
show(requests.delete(url + f"/notes/{j}"))
show(requests.delete(url + "/notes"))
show(requests.delete(url + "/notes", params={"author": "Иван"}))
show(requests.delete(url + "/notes", params={"author": "Иван"}))
show(requests.get(url + "/authors"))

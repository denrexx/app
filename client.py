from secrets import token_hex

import requests

url = "http://127.0.0.1:5000"

def show(r):
    print(r.request.method, r.url, r.status_code, r.text)

s = requests.Session()
user = {"username": "demo-" + token_hex(4), "password": token_hex(12)}
s.post(url + "/register", json=user).raise_for_status()
s.post(url + "/login", json=user).raise_for_status()

r = s.post(url + "/notes", json={"author": "Иван", "text": "Привет"})
show(r)
i = r.json()["id"]
r = s.post(url + "/notes", json={"author": "Анна", "text": "Учеба"})
show(r)
j = r.json()["id"]
show(s.post(url + "/notes", json={"text": "Нет автора"}))

show(s.get(url + f"/notes/{i}"))
show(s.put(url + f"/notes/{i}", json={"author": "Иван", "text": "Новый текст"}))
show(s.put(url + f"/notes/{i}", json={"text": "Нет автора"}))
show(s.patch(url + f"/notes/{i}", json={"text": "Исправленный текст"}))
show(s.patch(url + f"/notes/{i}", json={"author": "Иван"}))
show(s.post(url + f"/notes/{i}/like"))

for p in ({}, {"author": "Иван", "sort": "likes", "order": "desc", "limit": 1, "offset": 0},
          {"limit": "abc"}, {"offset": -1}, {"sort": "text"}, {"order": "up"}):
    show(s.get(url + "/notes", params=p))

show(s.get(url + "/authors"))
show(s.delete(url + f"/notes/{j}"))
show(s.get(url + f"/notes/{j}"))
show(s.put(url + f"/notes/{j}", json={"author": "Анна", "text": "Текст"}))
show(s.patch(url + f"/notes/{j}", json={"text": "Текст"}))
show(s.post(url + f"/notes/{j}/like"))
show(s.delete(url + f"/notes/{j}"))
show(s.delete(url + "/notes"))
show(s.delete(url + "/notes", params={"author": "Иван"}))
show(s.delete(url + "/notes", params={"author": "Иван"}))
show(s.get(url + "/authors"))

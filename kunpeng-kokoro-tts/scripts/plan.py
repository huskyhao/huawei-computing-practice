"""Chinese library announcements, written for this experiment."""
TEXT = {
    "short": "欢迎来到图书馆，请保持安静。",
    "long": "欢迎来到图书馆，请保持安静。您可以在一楼大厅借阅图书，也可以前往二楼的阅览室，离开时请带好随身物品。",
}
THREADS = (1, 2, 4, 8)
SID, SPEED, SR = 3, 1.0, 24000
SEED = 95471
TTS = "models/kokoro-int8-multi-lang-v1_1/"
ASR = "models/zipformer/"


def normalize(text):
    return "".join(c for c in text if c not in "，。 \n")


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(row[j]+1, new[-1]+1, row[j-1]+int(x != y)))
        row = new
    return row[-1]

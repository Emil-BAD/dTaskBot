import enum

class E(enum.Enum):
    k = 1
    l = 2

r = []
# r.remove(E.k)
print(not r)

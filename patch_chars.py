p = "bounce/tools/thumb.py"
s = open(p).read()
old = "CHARS = {\n"
new = "CHARS = {\n    \"prashna\": dict(avatar=\"prashna\", pose=\"neutral\", face=None, yaw=0),\n"
s = s.replace(old, new, 1)
open(p, "w").write(s)
print("patched")

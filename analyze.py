import subprocess

out = subprocess.run(["git", "grep", "-n", "calculate_brain_iq"], capture_output=True, text=True).stdout
print(out)
out2 = subprocess.run(["git", "grep", "-n", "iq_title"], capture_output=True, text=True).stdout
print(out2)
out3 = subprocess.run(["git", "grep", "-n", "brain_iq"], capture_output=True, text=True).stdout
print(out3)

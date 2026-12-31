set -eu
mkdir -p results
export PYTHONPATH=donors
gcc -std=c99 -O2 -fPIC -shared -Wall -Wextra -Werror -fsigned-char bridge.c -o bridge.so
sed "s/interpret(s.replace('.', ' '),'location')/interpret(s,'location')/" controller.py > first.py
sed 's/from controller/from first/' battery.py > initial.py
python3 initial.py compose >results/initial.txt
mv results/compose.csv results/initial.csv
rm first.py initial.py
python3 battery.py compose >results/composition.txt
python3 score.py >results/interpret.txt
python3 battery.py ladder >results/ladder.txt
python3 capacity.py >results/capacity.txt
python3 social.py >results/social.txt

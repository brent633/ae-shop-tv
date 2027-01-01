Air Excellence shop TV boards, scrambled. update.py makes new ones.

## Schedule board
- `schedule.py` reads one day of the schedule from ServiceTitan (read only), draws it with `board/board.js` and saves it, locked, on the `schedule` branch. `.github/workflows/schedule.yml` runs it: every minute from 6 to 10 AM Eastern, then about every 5 minutes until 6 PM, Monday to Saturday.
- This project and its logs are public. Print counts only, never names. `names.bin` (who is on which line) and `schedule.bin` are locked.
- `update.py` puts the schedule after every two boards, using `tvsched.bin`.

# Equipment loans

The office lends laptops, cameras, and projectors.

- `npm start` opens http://localhost:4400. The overview is at `/` and the overdue list is at `/overdue`.
- `npm test` runs the tests.
- `node jobs/notices.js` writes the reminder notices of the day to `data/notices.json`. A scheduler runs it at 07:00.
- `NOW=2026-05-12T06:30:00Z npm start` runs the app at another time.

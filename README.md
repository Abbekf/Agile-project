# Jöra – Gamified Challenge & Habit Tracking App

Jöra är en webbaserad applikation skapad som ett tvåveckors Agile-projekt. Syftet
är att motivera användare att genomföra träning, hälsosamma aktiviteter och
personliga utmaningar genom ett poängsystem och sociala interaktioner.

## Funktioner
- Skapa egna utmaningar
- Gå med i andras utmaningar
- Markera utmaningar som klara och få poäng
- Profil- och framstegsvy
- Flöde där man kan se vad andra gjort
- Responsiv frontend

## Tech Stack
| Del | Teknik |
|---|---|
| Backend | Python (Flask), REST API |
| Databas | SQLite lokalt (kan bytas till PostgreSQL i produktion) |
| Autentisering | JWT (tokens) |
| Frontend | React (Vite) |
| Versionskontroll | Git + GitHub |
| Arbetsprocess | Scrum / Agile (User stories, Sprint planning, Retrospective) |

---

## Backend – Installation & Körning

```bash
git clone https://github.com/Abbekf/Agile-project.git
cd Agile-project
pip install -r requirements.txt
flask run

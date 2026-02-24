# Jurassic Park Operations Console

A retro 1990s-style terminal web app for TTRPG games. Players log in to an InGen Jurassic Park operations terminal to monitor and control park systems -- zone gates, power, water, and communications.

The GM can secretly set systems "offline" to simulate sabotage, equipment failure, or dinosaur-related incidents.

## Quick Start

```bash
docker compose up -d
```

Open http://localhost:5000 in a browser.

## Default Users

| Username     | Password        | Role  | Display Name   |
|-------------|-----------------|-------|----------------|
| jarnold     | youdidit        | admin | R. Arnold      |
| dmalcolm    | lifefindsaway   | user  | Dr. I. Malcolm |
| rgrant      | velociraptor    | user  | Dr. A. Grant   |
| gamemaster  | ingsecret       | gm    | J. Hammond     |

Edit `config/users.yaml` to add or change users. Changes take effect on container restart.

## Access Levels

- **User** -- Read-only. Can view system status and zone states but cannot change anything.
- **Admin** -- Can toggle zone gates (lock/unlock), zone power (on/off), and control infrastructure systems.
- **GM** -- All admin powers plus: set any system to OFFLINE (players cannot fix this from the terminal), broadcast alerts to all connected terminals, mass overrides, direct state editing, and full state reset.

## Park Zones

13 zones, each with gate (locked/unlocked), power (on/off), and system status (online/offline):

Arrival Zone, Guest Area, Employee Area, Scientific Research, Classified Area, Restricted Access, Lagoon, Interactive Park, Guided Tour Park, Reserve 1-4.

## Infrastructure Systems

- **Power Plant** -- Main generator, backup generator, fuel reserves, load shedding
- **Water Systems** -- Main pump, treatment facility, reservoir level, lagoon flow, fire suppression
- **Communications** -- Radio, satellite uplink, intercom, PA system, emergency beacon, perimeter sensors

## Configuration

Config files are in `config/` and mounted as a Docker volume:

- `config/users.yaml` -- Player accounts, passwords, and roles
- `config/park_defaults.yaml` -- Initial state for all zones and infrastructure

Game state is stored in `data/park.db` (SQLite), also mounted as a volume for persistence across container restarts.

## GM Tips

- Use **GM Tools > Broadcast Alert** to push messages to all player terminals in real-time
- Use **GM Tools > Mass Zone Override** to take all zones offline at once (simulates a catastrophic power failure)
- Use **GM Tools > Edit State** for surgical changes (e.g., `zone.reserve_3.system=offline`)
- Use **GM Tools > Reset All State** to return everything to defaults between sessions

## Development

Run locally without Docker:

```bash
pip install -r requirements.txt
python -m app.main
```

The app serves on http://localhost:5000.

## Architecture

- **Backend**: Python / Flask / Flask-SocketIO (WebSockets for real-time alerts)
- **Frontend**: Vanilla HTML/CSS/JS terminal emulator with CRT effects
- **Database**: SQLite key-value store for game state
- **Deployment**: Single Docker container

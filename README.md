# Survivors-Like (Python Arcade)

A minimalist top‑down “survivors‑like” built with [Arcade](https://api.arcade.academy/). You move to kite enemies while your weapon systems fire automatically. The goal is to survive, level up, and choose upgrades. The program demonstrates clean modular design (OOP across entities), JSON save/load, rendering, and a simple upgrade system suitable for first‑semester Python coursework.

## Features
- Player movement, HP, damage & regen
- Enemies that path to the player
- Projectiles with speed, damage, pierce, collision
- Multiple weapons (e.g., rifle, orbiting blade, fire ring, homing dagger, auto‑turret)
- Level‑up choices (weapon unlock/upgrade; attribute upgrades)
- Pause menu with save/load and “Back to Menu”
- Simple HUD (HP/XP bars, score, time)

## Controls
- **WASD / Arrow Keys**: Move
- **Mouse**: Aim and select an upgrade when the level‑up panel appears
- **ESC**: Pause (Resume / Save / Load / Back to Menu)

## How to Run
Run the main.py file to start the game!

## Project Structure
```
main.py                    # Entry point
src/
  main_menu.py            # Window wrapper, integrates GameManager
  game_manager.py         # Game loop, spawning, upgrades, UI overlays
  player.py               # Player entity
  enemy.py                # Enemy entity
  projectile.py           # Projectile entity and collisions
  weapon.py               # Weapon classes & firing behaviour
  upgrade_system.py       # Upgrade selection (3 random choices)
  player_stats.py         # Stats model and level tracking
  ui.py                   # HUD rendering
  profile_manager.py      # Save/load JSON profile & slots
saves/
  slot1.json, slot2.json, slot3.json
```

## Notes for Tutors
- The game avoids heavy dependencies and uses only `arcade`. No system‑specific fonts required; a safe default is used.
- Text rendering uses cached `arcade.Text` objects to prevent Windows/DirectWrite issues.
- The program starts immediately and can be demonstrated within 3 minutes.
- If running on a lab machine, ensure the Python process has access to OpenGL (Arcade requirement).

## Future plan of the game
I created this game because I genuinely enjoy the “bullet heaven” genre —it perfectly mixes programming challenge with creative design. So this project is just a beginning and the foundation of a larger roguelite experience. During the semester break, I plan to expand it into a fully featured survival arena, drawing more influence from Vampire Survivors and League of Legends: Swarm.

1. Reworked Upgrade System
Branching upgrades instead of flat stat increases
Tiered weapon evolutions (e.g., Fire Ring → Inferno Halo)
Synergy bonuses when combining weapon types
More visible feedback: animations, area indicators, and damage numbers

2. Playable Characters
Multiple selectable heroes, each with unique base stats and starting weapons

3. Complete Maps and Stages
Different map biomes with boundaries and obstacles
Progressive enemy waves, bosses, and timed events
Map selection before entering the game loop

4. Expanded Content
Persistent meta-progression system
Unlockable abilities, achievements, and sound design
Improved UI transitions and menus


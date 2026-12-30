# Levels

1. Play goal, camera, character sizes and speeds from GDD and code.
2. A top-down plan with a scale in metres: passable area, obstacles, cover, objectives, spawns, markers with stable ids. No image model. Check routes, chokepoints and distances against real sizes and speeds.
3. `gk ref add <section> <id> <file> --caption "<revision>"`. You accept it inside `design/style/environment.md` and the section.
4. Build. Check colliders, navigation bake, spawns, camera bounds, and walk the main routes. Whatever the player can do to a thing (hit it, push it) gives an answer one sees or hears.

- The first level a player really plays goes in `kit.json`, `real_level`: its name, and the scenes or scripts that make it. From then on every visual ticket is looked at there.
- A rebuild must not overwrite scenes or edits made by hand. The scene changed since you planned: plan again from what is there.
- Ground colour is not navigation data. Count, capacity and starting occupants are three different values.
- Use the lighting and materials the game already has.

# LAST EXIT: a 15 second one-take shot, built in Blender with Python

    pip install bpy scikit-image scipy pillow        # Linux also needs libegl1 (compositor)
    python sim_fog.py 1 cache/fog1 & python sim_fog.py 2 cache/fog2 & wait
    python build.py                                  # -> cache/last_exit.blend
    python render.py still 60 stills/still.png       # 1920x804
    python render.py seq 1 360 && ./finish.sh        # 1280x536, resumable -> last_exit.mp4

- `lib.py`: noise, SDF sculpting, terrain, shader helpers
- `man.py`: figure, settled snow, IK walk, scarf cloth sim, lantern
- `world.py`: snowfield, ice, props, diner, city, fog banks, flakes
- `sim_fog.py`: 2D fluid simulation behind the fog banks (layered sheets, not true volumetrics)

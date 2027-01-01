# NKDR-E Remastered

Unofficial remaster of **North Kerbin Dynamics Renewed-Extended (NKDR-E)** for KSP 1.12.5 and BDArmory Plus: new models and textures for its nuclear weapons, and new explosion effects. **It works on its own; NKDR-E is not required.**

![In game: mushroom cloud with the shock front expanding around it](docs/ingame-explosion.jpg)
*In-game screenshot, with other visual mods installed.*

![In game: mushroom cloud with its stem and the dust around its base](docs/ingame-mushroom.jpg)
*The cloud after the flash has faded. In-game screenshot, with other visual mods installed.*

> **Beta.** So far only the six nuclear bombs and missiles are remastered. NKDR-E's other parts are not included yet.

![In game: the six remastered weapons in the editor](docs/ingame-weapons.jpg)
*The six remastered weapons in the editor. In-game screenshot.*

![Remastered weapons (lighter, in front) next to the originals. Blender renders.](docs/models.jpg)
*Blender renders. The remastered version is in front, the original behind it.*

![Explosion effects from the offline previewer](docs/effects.jpg)
*Explosion effects, drawn by the offline previewer in `Tools/` (Castle Bravo, Tsar Bomba, W88, Scud). Not in-game screenshots.*

## What it does

**Models and textures** (`GameData/nkdr-remastered`)
- B-83, Castle Bravo, Tsar Bomba, W88, nuclear Scud, Davy Crockett
- Part names, masses, colliders and attach nodes are NKDR-E's own, so existing craft files should keep working.
- Markings and paint schemes are partly invented; this is not a historical reference.

**With or without NKDR-E**
- Without NKDR-E: the six weapons are added as complete parts.
- With NKDR-E: its versions of the six get the new models and effects, and its other parts stay as they are. There are no duplicate parts.
- Craft that use other NKDR-E parts (conventional bombs, turrets, the Davy Crockett launcher and so on) still need NKDR-E.

**Explosion effects** (`GameData/nuke-fx`)
- A different cloud for each weapon: flash, fireball, then a mushroom cloud with a rolling cap
- Screen white-out, long-lasting light, refracting shock front, camera shake, and a boom that arrives at the speed of sound
- Also covers BDArmory's AIR-2 Genie.

**Behaviour changes**
- Fixes the Tsar Bomba, whose warhead never loads in NKDR-E because of a misplaced brace in its config
- Tsar Bomba: adjustable burst altitude (default 4000 m; 0 = impact)
- AIR-2 Genie: adjustable time fuse (default 10 s; 0 = off)
- New part: a MIRV bus with six 150 kt warheads

Yields are the original mods' values.

## Photosensitivity warning

Explosions turn the whole screen white and flicker once. Set `flash = 0` in `GameData/nuke-fx/settings.cfg` to turn the white-out off. The fireball itself stays very bright even then.

## Requirements

- KSP 1.12.5
- BDArmory Plus and its dependencies
- ModuleManager
- Harmony 2
- Optional: Waterfall, for the refracting shock front
- Optional: [NKDR-E](https://spacedock.info/mod/3551), for its other weapons

## Install

1. Install the requirements.
2. Copy the folders inside `GameData` into your KSP `GameData` folder.

To uninstall, delete `nkdr-remastered` and `nuke-fx`. Without NKDR-E, craft that use any of these weapons will no longer load; with it, only craft that use the MIRV bus are affected.

Not tested together with BDNukes or other mods that change BDArmory's nuclear effects.

## Building

- `Source/NukeFx/build.sh` compiles the plugin against your own copy of KSP. Edit the paths at the top first.
- `Tools/` holds the Python scripts that generate the models, textures, effects and part files. They need the original NKDR-E files.

## Credits

- **harpwner**: [North Kerbin Dynamics](https://spacedock.info/mod/214), the original mod
- **harpwner, cukkoo**: [North Kerbin Dynamic Renewed](https://spacedock.info/mod/2483)
- **josue, Brett_Ryland**: [NKDR-Extended](https://spacedock.info/mod/3551)
- **Tettu0530**: this remaster
- Models, textures, effects and code were made with the help of Claude, an AI assistant.

This project is not affiliated with or endorsed by the authors above.

## License

- Everything in `GameData` except the plugin DLL, and the images in `docs` and `Tools`: **CC BY-SA 4.0** (`LICENSE-ASSETS.txt`), same as NKDR-E
- The plugin and its source, and the scripts in `Tools`: **MIT** (`LICENSE-CODE.txt`)

---

## 日本語

KSP 1.12.5 と BDArmory Plus 用の、**NKDR-E の非公式リマスター**です。**NKDR-E がなくても単体で動きます。**核兵器6種のモデルとテクスチャ、爆発エフェクトを作り直しています。

- **必要なもの:** BDArmory Plus、ModuleManager、Harmony 2。Waterfall があると衝撃波で背景がゆがみます。
- **NKDR-E も入っている場合:** 核兵器6種の見た目とエフェクトだけが置き換わり、パーツは重複しません。通常爆弾や砲塔など、ほかのパーツを使うには NKDR-E が必要です。
- **導入:** `GameData` の中のフォルダを、KSP の `GameData` にコピーします。
- **注意:** 爆発時に画面全体が白くなり、一度明滅します。`nuke-fx/settings.cfg` の `flash = 0` で、画面全体の白飛びをオフにできますが、火球のまぶしさは残ります。

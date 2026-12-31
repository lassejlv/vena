# Text

`world.hud.text` draws real letters from fonts inside the program. They look the same on macOS, Windows and Linux, and are drawn at their exact size in pixels, from about 12 pixels up to a title.

```blood
w.hud.text(24.0,48.0,"Vågn op, vægter",size: 22.0)
let wide = w.hud.measure("Vågn op, vægter",vena.Label { size: 22.0 })
let lines = w.hud.wrap(speech,480.0,vena.Label { size: 22.0 })
```

`measure` and `wrap` need no window, so layout can be tested.

## Styles

| Style | Font | For |
|---|---|---|
| `.Sans` | Inter Medium | Almost everything |
| `.Mono` | Geist Mono Medium | Columns that have to line up |
| `.Display` | Inter Italic ExtraBold | Titles and big numbers |

Digits are equally wide in all three, so a timer does not shake. The fonts add 309 KB to a program. Their licence is in [vena/fonts](../vena/fonts/LICENSE.md), and the packaging scripts put it beside each game as `FONT-LICENSES.md`. Keep it there.

`hud.use_font(.Display,bytes)?` puts a game's own font behind a style. It takes a `.ttf` file with TrueType outlines and refuses anything else with a reason. What that font lacks still comes from the built-in ones. A variable font is drawn at its default weight. Glyph positions for cursive attachment, reverse chaining and the old `kern` table are not read.

## Which languages work

| Script | State |
|---|---|
| Latin | European languages, Turkish, Vietnamese, and most others written in Latin letters |
| Cyrillic | Russian, Ukrainian, Belarusian, Bulgarian, Serbian, Macedonian, Kazakh, Tatar, Mongolian. Local letter shapes for Bulgarian and Serbian are not chosen |
| Greek | Modern. Not the accents of ancient Greek |
| Hebrew | With vowel points |
| Arabic | Arabic, Persian and Urdu, with joined letters and vowel marks. Urdu is set in the common Arabic style, not Nastaliq |
| Everything else | A box for each character. That includes Chinese, Japanese, Korean, Thai, the scripts of India, and emoji |

A character without a glyph is always a visible box, never another letter. A game's own font can add characters for scripts that need no special shaping, such as Armenian, Georgian or Japanese. It cannot add Thai, Devanagari or other scripts whose letters move around.

Kerning, ligatures, combining marks and joined letters come from the fonts' own tables. Inter turns `->` into an arrow and the x in `2x4` into a multiplication sign. Set `tracking` to anything but 0 and these optional ligatures are off. Tracking never pulls joined Arabic letters apart.

Text that runs from right to left can hold numbers, brackets and Latin names. The first letter decides the direction of the line. `align` still means the left or right side of the screen, so align Arabic and Hebrew to the right yourself. Characters that embed or isolate a direction are ignored.

## Breaking lines

`wrap` breaks at spaces, after hyphens and dashes inside words, and at `\n`. A no-break space holds. A word that is too wide alone is cut between letters, never between a letter and its mark. No line measures wider than the width, unless a single letter does. In a paragraph from right to left, a line that would start in the other direction gets an invisible mark, so draw the lines as they come.

Shaping a line takes roughly 10 to 20 microseconds. `text` keeps the lines it has shaped, but `measure` and `wrap` start over every time. Keep their result while the text and the width stay the same.

## How it works

`text_face.blood` reads the font, `text_order.blood` finds the directions, `text_shape.blood` turns characters into glyphs, and `text_outline.blood` fills their outlines. `text_cache.blood` keeps the drawn glyphs in one gray texture that both backends upload. It starts at 1024 pixels square. When it is full it starts over with what the frame needs, and only a frame that needs more makes it larger, up to 4096. Beyond that, letters lose detail instead of disappearing. A letter above 320 pixels is stretched from that size.

Metal blends HUD edges in linear light and Vulkan in sRGB. `hud.frag` bends the coverage of letters on Metal so that they look equally heavy. Rectangles that are partly see-through still differ a little between the two.

To change a font, a weight or the characters, edit `scripts/fonts.py` and run `uv run scripts/fonts.py`. It downloads pinned versions of the originals and writes `text_fonts.blood`. Glyph numbers in `text_tests.blood` then have to be taken from HarfBuzz again.

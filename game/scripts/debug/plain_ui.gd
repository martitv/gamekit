class_name PlainUi
## The look of what is only there for those who make the game: the key list, a demo's words, the buttons of a playtest. Dark, small, readable on any
## ground. The game's own interface is not made of this.

const TEXT: Color = Color(0.92, 0.9, 0.86)
const FAINT: Color = Color(0.68, 0.66, 0.62)
const BAD: Color = Color(1.0, 0.5, 0.4)


static func text(words: String, color: Color = TEXT, size: int = 14) -> Label:
	var label: Label = Label.new()
	label.text = words
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override(&"font_size", size)
	label.add_theme_color_override(&"font_color", color)
	return label


static func plate(alpha: float = 0.75) -> StyleBoxFlat:
	var box: StyleBoxFlat = StyleBoxFlat.new()
	box.bg_color = Color(0.06, 0.06, 0.07, alpha)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(6.0)
	box.content_margin_left = 10.0
	box.content_margin_right = 10.0
	return box


static func button(words: String) -> Button:
	var made: Button = Button.new()
	made.text = words
	made.focus_mode = Control.FOCUS_NONE  # Space belongs to the game
	made.add_theme_font_size_override(&"font_size", 14)
	return made

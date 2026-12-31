class_name TurnBanner
extends PanelContainer
## The card that stops the board for a beat: the day and the side taking it, an
## ambush sprung, an army fallen, the result of a save.
##
## The design system's cream panel, like the Command Power card it alternates
## with — a beat lands *on* the board and is read across the room, where the
## docked bars are slate chrome beside it.
##
## Over the cinematic 3D board it is a title across the frame instead: a dark band
## that lets the table show through, between two gold rules that open from the middle.
##
## Presentation only, and only the words: how long a beat holds, what a press does
## to it and where it sits are BattleAnimator's.

const _PAD_X := 14
const _PAD_Y := 8
const _BAND := Color(0.03, 0.035, 0.05, 0.72)
## How far in from each end the band and its rules have faded to full.
const _FADE := 0.3
const _OPEN_SECONDS := 0.35

var _label: Label
var _titled := false
## How far the title has opened, 0 to 1.
var _opened := 1.0:
	set(value):
		_opened = value
		_label.modulate.a = value
		queue_redraw()


func _ready() -> void:
	_build()


func _build() -> void:
	var margin := UiKit.pad(null, _PAD_X, _PAD_Y)
	add_child(margin)

	_label = UiTheme.banner_label("", UiTheme.INK)
	margin.add_child(_label)
	_dress()


func announce(text: String) -> void:
	_label.text = text
	_dress()
	if not _titled or BoardBeat.still():
		_opened = 1.0
		return
	_opened = 0.0
	(
		create_tween()
		. tween_property(self, "_opened", 1.0, _OPEN_SECONDS)
		. set_trans(Tween.TRANS_CUBIC)
		. set_ease(Tween.EASE_OUT)
	)


## The card or the title, asked on each beat since `V` may have changed the board.
func _dress() -> void:
	_titled = RenderTier.cinematic() and Settings.board_3d
	var box: StyleBox = StyleBoxEmpty.new() if _titled else UiTheme.panel_box()
	add_theme_stylebox_override("panel", box)
	_label.add_theme_color_override("font_color", UiTheme.PAPER_RAISED if _titled else UiTheme.INK)
	_label.add_theme_font_size_override(
		"font_size", UiTheme.SIZE_WORDMARK if _titled else UiTheme.SIZE_BANNER
	)
	custom_minimum_size.x = get_viewport_rect().size.x if _titled else 0.0
	queue_redraw()


func _draw() -> void:
	if not _titled:
		return
	_draw_faded(Rect2(Vector2.ZERO, size), Color(_BAND, _BAND.a * _opened))
	var wide := size.x * _opened
	for y: float in [0.0, size.y - 1.0]:
		_draw_faded(Rect2((size.x - wide) / 2.0, y, wide, 1.0), UiTheme.SELECT_GOLD)


## A bar solid in the middle and gone at both ends.
func _draw_faded(bar: Rect2, ink: Color) -> void:
	var clear := Color(ink, 0.0)
	var stops: Array[float] = [0.0, _FADE, 1.0 - _FADE, 1.0]
	var inks: Array[Color] = [clear, ink, ink, clear]
	for i in 3:
		var from := bar.position.x + bar.size.x * stops[i]
		var to := bar.position.x + bar.size.x * stops[i + 1]
		draw_polygon(
			[
				Vector2(from, bar.position.y),
				Vector2(to, bar.position.y),
				Vector2(to, bar.end.y),
				Vector2(from, bar.end.y),
			],
			[inks[i], inks[i + 1], inks[i + 1], inks[i]]
		)


## What the card is saying, for a driven flow that has to check the words rather
## than only that a card is up.
func announced() -> String:
	return _label.text

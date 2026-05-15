from __future__ import annotations
from cli_chess.utils.ui_common import repaint_ui
from prompt_toolkit.layout import Window, FormattedTextControl, D
from prompt_toolkit.formatted_text import StyleAndTextTuples
from prompt_toolkit.mouse_events import MouseEvent, MouseEventType
from prompt_toolkit.widgets import Box
from typing import Callable, TYPE_CHECKING
if TYPE_CHECKING:
    from cli_chess.modules.board import BoardPresenter


class BoardView:
    def __init__(self, presenter: BoardPresenter, initial_board_output: list):
        self.presenter = presenter
        self._board_output_list = initial_board_output
        self.board_output = FormattedTextControl(self._get_fragments, focusable=False, show_cursor=False)
        self._container = self._create_container()

    def _create_container(self):
        """Create the Board container"""
        return Box(Window(
            self.board_output,
            always_hide_cursor=True,
            width=D(max=18, preferred=18),
            height=D(max=9, preferred=9)
        ), padding=1)

    def _get_fragments(self) -> StyleAndTextTuples:
        """Returns the current board as a list of formatted-text fragments.
           Square fragments carry a per-square mouse handler; rank/file labels do not.
        """
        return self._build_fragments(self._board_output_list)

    def _build_fragments(self, board_output_list: list) -> StyleAndTextTuples:
        """Builds the formatted-text fragments for a single board snapshot.
           Each square emits a fragment whose text is exactly two characters
           wide (piece + space, or two spaces) so the grid stays aligned.
        """
        fragments: StyleAndTextTuples = []

        for square in board_output_list:
            rank_label = square['rank_label']
            if rank_label:
                fragments.append(("class:rank-label", rank_label))

            square_style = f"class:{square['square_display_color']}.{square['piece_display_color']}"
            piece_str = square['piece_str']
            text = piece_str + " " if piece_str else "  "
            fragments.append((square_style, text, self._make_mouse_handler(square['square_number'])))

            if square['is_end_of_rank']:
                fragments.append(("", "\n"))

        file_labels = " " + self.presenter.get_file_labels()
        fragments.append(("class:file-label", file_labels))

        return fragments

    def _make_mouse_handler(self, square_number: int) -> Callable[[MouseEvent], object]:
        """Builds a mouse-event handler bound to a specific board square."""
        def handler(mouse_event: MouseEvent):
            if mouse_event.event_type == MouseEventType.MOUSE_DOWN:
                self.presenter.handle_mouse_down(square_number)
            elif mouse_event.event_type == MouseEventType.MOUSE_UP:
                self.presenter.handle_mouse_up(square_number)
            else:
                return NotImplemented
        return handler

    def update(self, board_output_list: list):
        """Updates the board output with the latest display data"""
        self._board_output_list = board_output_list
        repaint_ui()

    def __pt_container__(self) -> Box:
        """Returns this container"""
        return self._container

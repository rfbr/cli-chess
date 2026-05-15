from cli_chess.modules.board import BoardModel, BoardPresenter
from cli_chess.utils.config import GameConfig
from os import remove
import chess
from unittest.mock import Mock
import pytest


@pytest.fixture
def game_config():
    cfg = GameConfig("unit_test_config_mouse.ini")
    yield cfg
    remove(cfg.full_filename)


@pytest.fixture
def model():
    return BoardModel()


@pytest.fixture
def on_move_submit():
    return Mock()


@pytest.fixture
def presenter(model: BoardModel, game_config: GameConfig, on_move_submit: Mock, monkeypatch):
    monkeypatch.setattr('cli_chess.modules.board.board_presenter.game_config', game_config)
    return BoardPresenter(model, on_move_submit=on_move_submit)


def test_mouse_down_on_own_piece_arms_it(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    presenter.handle_mouse_down(chess.E2)
    assert model.selected_square == chess.E2
    assert presenter._pending_from == chess.E2
    on_move_submit.assert_not_called()


def test_mouse_down_on_empty_square_does_not_arm(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    presenter.handle_mouse_down(chess.E4)
    assert model.selected_square is None
    assert presenter._pending_from is None
    on_move_submit.assert_not_called()


def test_mouse_down_on_opponent_piece_does_not_arm(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    presenter.handle_mouse_down(chess.E7)
    assert model.selected_square is None
    assert presenter._pending_from is None
    on_move_submit.assert_not_called()


def test_re_clicking_armed_square_deselects(model: BoardModel, presenter: BoardPresenter):
    presenter.handle_mouse_down(chess.E2)
    presenter.handle_mouse_down(chess.E2)
    assert model.selected_square is None
    assert presenter._pending_from is None


def test_clicking_different_own_piece_re_arms(model: BoardModel, presenter: BoardPresenter):
    presenter.handle_mouse_down(chess.E2)
    presenter.handle_mouse_down(chess.D2)
    assert model.selected_square == chess.D2
    assert presenter._pending_from == chess.D2


def test_click_click_legal_target_submits_move(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    presenter.handle_mouse_down(chess.E2)
    presenter.handle_mouse_up(chess.E2)  # click released on same sq -> stays armed
    presenter.handle_mouse_down(chess.E4)
    on_move_submit.assert_called_once_with("e2e4")


def test_mouse_up_same_square_keeps_arm(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    presenter.handle_mouse_down(chess.E2)
    presenter.handle_mouse_up(chess.E2)
    assert presenter._pending_from == chess.E2
    assert model.selected_square == chess.E2
    on_move_submit.assert_not_called()


def test_drag_to_legal_target_submits_move(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    presenter.handle_mouse_down(chess.E2)
    presenter.handle_mouse_up(chess.E4)
    on_move_submit.assert_called_once_with("e2e4")


def test_drag_to_invalid_square_clears(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    presenter.handle_mouse_down(chess.E2)
    presenter.handle_mouse_up(chess.A8)
    on_move_submit.assert_not_called()
    assert presenter._pending_from is None
    assert model.selected_square is None


def test_white_pawn_promotion_auto_queens(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    model.set_fen("k7/4P3/8/8/8/8/8/4K3 w - - 0 1")
    presenter.handle_mouse_down(chess.E7)
    presenter.handle_mouse_up(chess.E8)
    on_move_submit.assert_called_once_with("e7e8q")


def test_black_pawn_promotion_auto_queens(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    model.set_fen("4k3/8/8/8/8/8/4p3/K7 b - - 0 1")
    presenter.handle_mouse_down(chess.E2)
    presenter.handle_mouse_up(chess.E1)
    on_move_submit.assert_called_once_with("e2e1q")


def test_callback_value_error_clears_selection(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    on_move_submit.side_effect = ValueError("Illegal move: e2e4")
    presenter.handle_mouse_down(chess.E2)
    presenter.handle_mouse_up(chess.E4)
    # The submit callback raised — pending state must be cleared so the
    # board highlights vanish.
    assert presenter._pending_from is None
    assert model.selected_square is None


def test_failed_move_without_raising_still_clears_selection(model: BoardModel, presenter: BoardPresenter, on_move_submit: Mock):
    # Simulate the user_input_received behavior of swallowing ValueError. The
    # presenter should still detect the failure (selected_square not cleared)
    # and clear the pending state.
    def swallow(_move: str) -> None:
        # The make_move chain raises before clearing selected_square; if the
        # outer callback eats the exception, the model stays armed.
        try:
            model.make_move("invalid")  # raises ValueError
        except ValueError:
            pass
    on_move_submit.side_effect = swallow

    presenter.handle_mouse_down(chess.E2)
    presenter.handle_mouse_up(chess.E4)
    assert presenter._pending_from is None
    assert model.selected_square is None


def test_clear_selection_resets_state(model: BoardModel, presenter: BoardPresenter):
    presenter.handle_mouse_down(chess.E2)
    assert model.selected_square == chess.E2

    presenter.clear_selection()
    assert presenter._pending_from is None
    assert model.selected_square is None
    assert presenter._mouse_down_sq is None


def test_is_selection_active(model: BoardModel, presenter: BoardPresenter):
    assert not presenter.is_selection_active()
    presenter.handle_mouse_down(chess.E2)
    assert presenter.is_selection_active()
    presenter.clear_selection()
    assert not presenter.is_selection_active()

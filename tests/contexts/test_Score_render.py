import aifc
import logging
import platform

import pytest

from supriya import Score, default, output_path, render

# 3.13 would exit with 0
# develop as of 2025/02/11 exits with -11 (why??)
EXPECTED_EXIT_CODES_NIX = (0, -11)
EXPECTED_EXIT_CODES_WINDOWS = (0, 1, 3221225477)


@pytest.fixture(autouse=True)
def use_caplog(caplog) -> None:
    caplog.set_level(logging.DEBUG)


@pytest.fixture
def context() -> Score:
    context = Score()
    with context.at(0), context.add_synthdefs(default):
        context.add_synth(default, frequency=440.0)
    with context.at(1):
        context.add_synth(default, frequency=550.0)
    with context.at(2):
        context.add_synth(default, frequency=660.0)
    with context.at(3):
        context.do_nothing()
    return context


HASHES = [
    "3d1e4952f15a37f083556a8315359c33b31bc3788bed0250ec8f90154031211f",
    "978db4f383536d5cc9b0f0f9b06f30e7c8fe17ece536852794d239f8358bd5de",
    "a986863896e0b5754ef2966ba4dcddf724a0c1f0e4b2811ff29bda991a95bdd5",
    "2ced298907952231f6cdceb661b116791cc2a20519fdf4690de651e903ee56fd",
    "2f8630c17d7fa59a6df564b94dac32ab4504fd34968e73ac48a919824a4e1ed9",
    "3d1e4952f15a37f083556a8315359c33b31bc3788bed0250ec8f90154031211f",
    "7cd0912cafea899d3bab52c1c9a34b329e70bf266e1a454f2ae2f8b51ecab25e",
    "3d1e4952f15a37f083556a8315359c33b31bc3788bed0250ec8f90154031211f",
]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "render_kwargs, expected_path, expected_channel_count, expected_duration, expected_sample_rate",
    [
        (
            lambda path: {},
            lambda path: output_path / f"score-{HASHES[0]}.aiff",
            8,
            3.0,
            44100,
        ),
        (
            lambda path: {"duration": 1.5},
            lambda path: output_path / f"score-{HASHES[1]}.aiff",
            8,
            1.5,
            44100,
        ),
        (
            lambda path: {"output_bus_channel_count": 2, "duration": 2.5},
            lambda path: output_path / f"score-{HASHES[2]}.aiff",
            2,
            2.5,
            44100,
        ),
        (
            lambda path: {"output_bus_channel_count": 2, "duration": 3.0},
            lambda path: output_path / f"score-{HASHES[3]}.aiff",
            2,
            3.0,
            44100,
        ),
        (
            lambda path: {"output_bus_channel_count": 2, "duration": 3.5},
            lambda path: output_path / f"score-{HASHES[4]}.aiff",
            2,
            3.5,
            44100,
        ),
        (
            lambda path: {"render_directory_path": path},
            lambda path: output_path / f"score-{HASHES[5]}.aiff",
            8,
            3.0,
            44100,
        ),
        (
            lambda path: {"output_file_path": path / "foo.aiff"},
            lambda path: path / "foo.aiff",
            8,
            3.0,
            44100,
        ),
        (
            lambda path: {"sample_rate": 48000},
            lambda path: output_path / f"score-{HASHES[6]}.aiff",
            8,
            3.0,
            48000,
        ),
        (lambda path: {"suppress_output": True}, lambda path: None, 8, 3.0, 44100),
    ],
)
async def test_render(
    context: Score,
    expected_channel_count,
    expected_duration,
    expected_path,
    expected_sample_rate,
    render_kwargs,
    tmp_path,
) -> None:
    actual_path, actual_exit_code = await context.render(**render_kwargs(tmp_path))
    assert actual_exit_code in (
        EXPECTED_EXIT_CODES_WINDOWS
        if platform.system() == "Windows"
        else EXPECTED_EXIT_CODES_NIX
    )
    assert actual_path == expected_path(tmp_path)
    if actual_path is None:
        return
    assert actual_path.exists()
    with actual_path.open("rb") as file_pointer:
        aifc_file = aifc.open(file_pointer)
        (
            actual_channel_count,
            _,
            actual_sample_rate,
            actual_frame_count,
            _,
            _,
        ) = aifc_file.getparams()
        assert actual_channel_count == expected_channel_count
        assert actual_sample_rate == expected_sample_rate
        assert round(actual_frame_count / actual_sample_rate, 2) == expected_duration


def test___render__(context: Score) -> None:
    expected_path = output_path / f"score-{HASHES[7]}.aiff"
    if expected_path.exists():
        expected_path.unlink()
    actual_path, actual_exit_code = render(context)
    assert actual_exit_code in (
        EXPECTED_EXIT_CODES_WINDOWS
        if platform.system() == "Windows"
        else EXPECTED_EXIT_CODES_NIX
    )
    assert actual_path == expected_path
    with expected_path.open("rb") as file_pointer:
        aifc_file = aifc.open(file_pointer)
        (
            actual_channel_count,
            _,
            actual_sample_rate,
            actual_frame_count,
            _,
            _,
        ) = aifc_file.getparams()
        assert actual_channel_count == 8
        assert actual_sample_rate == 44100
        assert round(actual_frame_count / actual_sample_rate, 2) == 3.0

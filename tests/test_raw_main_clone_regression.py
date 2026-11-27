from argparse import Namespace
from io import StringIO
from unittest.mock import Mock

import pytest

from httpie import core
from httpie.context import Environment
from httpie.status import ExitStatus


@pytest.fixture
def command_parts(monkeypatch, tmp_path):
    env = Environment(config_dir=tmp_path, stdout=StringIO(), stderr=StringIO())
    parser = Mock()
    parser.parse_args.return_value = Namespace()
    program = Mock(return_value=ExitStatus.SUCCESS)
    update_check = Mock()
    monkeypatch.setattr(core.plugin_manager, 'load_installed_plugins', Mock())
    monkeypatch.setattr(core, 'check_updates', update_check)
    return env, parser, program, update_check


@pytest.mark.parametrize('phase', ['parser', 'program'])
@pytest.mark.parametrize('traceback', [False, True], ids=['normal', 'traceback'])
@pytest.mark.parametrize(
    'exception_type, args, status',
    [
        pytest.param(KeyboardInterrupt, (), ExitStatus.ERROR_CTRL_C, id='interrupt'),
        pytest.param(SystemExit, (0,), ExitStatus.SUCCESS, id='exit-zero'),
        pytest.param(SystemExit, (2,), ExitStatus.ERROR, id='exit-nonzero'),
        pytest.param(SystemExit, (None,), ExitStatus.ERROR, id='exit-none'),
        pytest.param(SystemExit, ('invalid',), ExitStatus.ERROR, id='exit-message'),
    ],
)
def test_exit_handling_by_phase(command_parts, phase, traceback, exception_type, args, status):
    env, parser, program, update_check = command_parts
    exc = exception_type(*args)
    failing_call = parser.parse_args if phase == 'parser' else program
    failing_call.side_effect = exc
    argv = ['http', '--traceback'] if traceback else ['http']

    if traceback and status != ExitStatus.SUCCESS:
        with pytest.raises(exception_type) as caught:
            core.raw_main(parser, program, args=argv, env=env)
        assert caught.value is exc
    else:
        assert core.raw_main(parser, program, args=argv, env=env) == status

    assert env.stderr.getvalue() == ('' if status == ExitStatus.SUCCESS else '\n')
    if phase == 'parser':
        update_check.assert_not_called()
        program.assert_not_called()
    else:
        update_check.assert_called_once_with(env)
        program.assert_called_once_with(args=parser.parse_args.return_value, env=env)


def test_update_check_stays_outside_exit_handlers(command_parts):
    env, parser, program, update_check = command_parts
    update_check.side_effect = SystemExit(2)

    with pytest.raises(SystemExit) as caught:
        core.raw_main(parser, program, args=['http'], env=env)

    assert caught.value.code == 2
    assert env.stderr.getvalue() == ''
    program.assert_not_called()

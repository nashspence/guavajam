"""The installed generator consumes its native invocation and dispatch promise."""
from contextlib import redirect_stdout,redirect_stderr
from dataclasses import replace
import io
import runpy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from a_guavajam_static_website_generator import renderer as runtime
from a_guavajam_static_website_generator.contracts import cli


class CliDispatchTests(unittest.TestCase):
    arguments=["--repo",".","--revision","a"*40,"--output","new","--unsigned-preview"]

    def test_named_routes_consume_the_native_command_table_and_forward_remaining_arguments(self):
        self.assertIs(cli.COMMANDS,runtime.COMMANDS)
        with patch.object(runtime,"main",return_value=19) as selected:
            with self.assertRaises(SystemExit) as result:
                runpy.run_module("a_guavajam_static_website_generator.__main__",run_name="__main__")
            self.assertEqual(19,result.exception.code)
            selected.assert_called_once_with()
        self.assertIs(cli.DISPATCH,cli.OBLIGATIONS[cli.DISPATCH.identifier])
        for command,module in cli.COMMANDS.items():
            if command==cli.DISPATCH.parameter("default_command"):continue
            with self.subTest(command=command):
                target=SimpleNamespace(main=lambda argv:("selected",argv))
                with patch("importlib.import_module",return_value=target) as selected:
                    with patch.object(runtime,"argument_parser") as parser:
                        self.assertEqual(("selected",["--original","opaque value"]),
                                         runtime.main([command,"--original","opaque value"]))
                    parser.assert_not_called()
                selected.assert_called_once_with("."+module,"a_guavajam_static_website_generator")

    def test_implicit_and_explicit_default_reach_the_same_native_parser_and_renderer(self):
        self.assertIs(cli.renderer,runtime.argument_parser)
        calls=[]
        for prefix in ([],[cli.DISPATCH.parameter("default_command")]):
            with self.subTest(prefix=prefix),redirect_stdout(io.StringIO()) as stream:
                with patch.object(runtime,"render",return_value=3) as render:
                    self.assertEqual(0,runtime.main([*prefix,*self.arguments]))
                calls.append(render.call_args)
                self.assertIn("Wrote 3 source document view(s)",stream.getvalue())
        self.assertEqual(calls[0],calls[1])

    def test_default_selection_consumes_the_native_parameter_instead_of_a_hard_coded_command(self):
        changed=replace(cli.DISPATCH,parameters=(("default_command","draw"),))
        with patch.object(runtime,"DISPATCH",changed),patch.object(runtime,"COMMANDS",dict(cli.COMMANDS)|{"draw":"renderer"}):
            with patch("importlib.import_module") as selected,patch.object(runtime,"render",return_value=0):
                with redirect_stdout(io.StringIO()):self.assertEqual(0,runtime.main(["draw",*self.arguments]))
            selected.assert_not_called()

    def test_invalid_and_help_invocations_exit_before_rendering_or_importing_commands(self):
        for arguments,code in ((["--help"],0),(["render","--help"],0),([],2),
                               (["unknown-command"],2),(["--unknown-option"],2),(["render","--unknown-option"],2)):
            with self.subTest(arguments=arguments),patch.object(runtime,"render") as render:
                with patch("importlib.import_module") as selected:
                    with redirect_stdout(io.StringIO()) as stdout,redirect_stderr(io.StringIO()) as stderr:
                        with self.assertRaises(SystemExit) as result:runtime.main(arguments)
                self.assertEqual(code,result.exception.code)
                render.assert_not_called();selected.assert_not_called()
                if code==2:
                    self.assertEqual("",stdout.getvalue());self.assertIn("error:",stderr.getvalue())
                else:self.assertIn("usage:",stdout.getvalue())


if __name__=="__main__":
    unittest.main()

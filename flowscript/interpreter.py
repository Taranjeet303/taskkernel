from .ast_nodes import (
    NumberLiteral, StringLiteral, BooleanLiteral, Identifier,
    BinaryOp, UnaryOp, Call, MemberAccess, ListLiteral, RecordLiteral,
    TaskDef, StepDef,
)
from .environment import Environment
from .errors import FlowRuntimeError, RetrySignal
from .builtins import BUILTINS
from typing import Callable
import time
from .sanitization import (
    sanitize_url,
    sanitize_data,
)
from .security import (
    enforce_builtin_policy,
    is_playground_mode,
    PLAYGROUND_STATEMENT_BUDGET,
    PLAYGROUND_MAX_LOG_EVENTS,
)


class ReturnSignal(Exception):
    """Not an error — used to unwind the call stack back to a task call
    when a `return` statement executes, carrying the returned value."""
    def __init__(self, value):
        self.value = value


class Interpreter:
    
    def __init__(
        self,
        log_callback: Callable[[dict], None] | None = None,
        max_statements: int = 100_000,
    ):
        if (
            not isinstance(max_statements, int)
            or isinstance(max_statements, bool)
            or max_statements <= 0
        ):
            raise ValueError("max_statements must be a positive integer.")
        self.globals = Environment()
        self.tasks = {}
        self.log_callback = log_callback
        self.current_step = None
        self.step_counter = 0
        self.current_step_index: int | None = None
        self.current_attempt: int | None = None
        self.in_on_fail = False
        self.retry_disabled = False

         # Statement execution budget
        self.max_statements = (
            min(max_statements, PLAYGROUND_STATEMENT_BUDGET)
            if is_playground_mode()
            else max_statements
        )

        self.executed_statements = 0
        self.emitted_log_events = 0

    def emit_log(self, event: dict):
        if self.log_callback:
            if is_playground_mode():
                if self.emitted_log_events >= PLAYGROUND_MAX_LOG_EVENTS:
                    return

                self.emitted_log_events += 1

            try:
                enriched_event = event.copy()

                enriched_event.setdefault(
                    "step_index",
                    self.current_step_index
                )

                enriched_event.setdefault(
                    "attempt",
                    self.current_attempt
                )

                if self.in_on_fail:
                   metadata = dict(
                      enriched_event.get("event_metadata") or {}
                    )

                   metadata.setdefault(
                        "phase",
                        "final_on_fail" if self.retry_disabled else "on_fail"
                    )

                   enriched_event["event_metadata"] = metadata

                self.log_callback(
                    sanitize_data(enriched_event)
                )

            except Exception:
                # Logging failures must not interrupt workflow execution.
                pass

    def is_number(self, value) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)    

    def evaluate(self, node, env: Environment):
        """Dispatch to the correct eval_* method based on node type."""
        method_name = f"eval_{type(node).__name__}"
        method = getattr(self, method_name, None)

        if method is None:
            raise FlowRuntimeError(
                f"No evaluator for node type {type(node).__name__}",
                getattr(node, "line", 0),
                getattr(node, "col", 0),
            )

        return method(node, env)

     
    # ---------- literals ----------

    def eval_NumberLiteral(self, node: NumberLiteral, env: Environment):
        return node.value

    def eval_StringLiteral(self, node: StringLiteral, env: Environment):
        return node.value

    def eval_BooleanLiteral(self, node: BooleanLiteral, env: Environment):
        return node.value

    def eval_Identifier(self, node: Identifier, env: Environment):
        return env.get(node.name, node.line, node.col)

    # ---------- binary / unary ----------

    def eval_BinaryOp(self, node: BinaryOp, env: Environment):
        
        op = node.operator

        if op == "and":
            left = self.evaluate(node.left, env)

            if not bool(left):
                return False

            right = self.evaluate(node.right, env)
            return bool(right)

        if op == "or":
            left = self.evaluate(node.left, env)

            if bool(left):
                return True

            right = self.evaluate(node.right, env)
            return bool(right)

        left = self.evaluate(node.left, env)
        right = self.evaluate(node.right, env)

        if op == "+":
            if self.is_number(left) and self.is_number(right):
                return left + right

            if isinstance(left, str) and isinstance(right, str):
                return left + right

            raise FlowRuntimeError(
                f"Cannot apply '+' to {type(left).__name__} and {type(right).__name__}",
                node.line,
                node.col,
            )

        if op == "-":
            if self.is_number(left) and self.is_number(right):
                return left - right

            raise FlowRuntimeError(
                f"Cannot apply '-' to {type(left).__name__} and {type(right).__name__}",
                node.line,
                node.col,
            )

        if op == "*":
            if self.is_number(left) and self.is_number(right):
                return left * right


            raise FlowRuntimeError(
                f"Cannot apply '*' to {type(left).__name__} and {type(right).__name__}",
                node.line,
                node.col,
            )

        if op == "/":
            if not self.is_number(left) or not self.is_number(right):
                raise FlowRuntimeError(
                    f"Cannot apply '/' to {type(left).__name__} and {type(right).__name__}",
                    node.line,
                    node.col,
                )

            if right == 0:
                raise FlowRuntimeError(
                    "Division by zero.",
                    node.line,
                    node.col,
                )

            return left / right

        if op == "==":
            return left == right


        if op == "!=":
            return left != right


        if op == "<":
            if self.is_number(left) and self.is_number(right):
                return left < right

            raise FlowRuntimeError(
                f"Cannot apply '<' to {type(left).__name__} and {type(right).__name__}",
                node.line,
                node.col,
            )


        if op == ">":
            if self.is_number(left) and self.is_number(right):
                return left > right

            raise FlowRuntimeError(
                f"Cannot apply '>' to {type(left).__name__} and {type(right).__name__}",
                node.line,
                node.col,
            )


        if op == "<=":
            if self.is_number(left) and self.is_number(right):
                return left <= right

            raise FlowRuntimeError(
                f"Cannot apply '<=' to {type(left).__name__} and {type(right).__name__}",
                node.line,
                node.col,
            )


        if op == ">=":
            if self.is_number(left) and self.is_number(right):
                return left >= right

            raise FlowRuntimeError(
                f"Cannot apply '>=' to {type(left).__name__} and {type(right).__name__}",
                node.line,
                node.col,
            )


        

        raise FlowRuntimeError(f"Unknown operator '{op}'", node.line, node.col)

    def eval_UnaryOp(self, node: UnaryOp, env: Environment):
        operand = self.evaluate(node.operand, env)

        if node.operator == "not":
            return not bool(operand)

        if node.operator == "-":
            if self.is_number(operand):
                return -operand

            raise FlowRuntimeError(
                f"Cannot apply unary '-' to {type(operand).__name__}",
                node.line,
                node.col,
            )

        raise FlowRuntimeError(
            f"Unknown unary operator '{node.operator}'",
            node.line,
            node.col,
    )
  # ---------- collections / members ---------------

    def eval_MemberAccess(self, node: MemberAccess, env: Environment):
        base = self.evaluate(node.base, env)

        if not isinstance(base, dict):
            raise FlowRuntimeError(
                "Member access is only supported on records.",
                node.line,
                node.col,
            )

        if node.member not in base:
            raise FlowRuntimeError(
                f"Record has no member '{node.member}'",
                node.line,
                node.col,
            )

        return base[node.member]

    def eval_ListLiteral(self, node: ListLiteral, env: Environment):
        result = []

        for element in node.elements:
            result.append(self.evaluate(element, env))

        return result

    def eval_RecordLiteral(self, node: RecordLiteral, env: Environment):
        result = {}

        for key, value in node.fields.items():
            result[key] = self.evaluate(value, env)

        return result
 # ------------------ calls ----------------
    def eval_Call(self, node: Call, env: Environment):
        name = node.callee.name

        # Check built-in functions first
        builtin = BUILTINS.get(name)

        if builtin is not None:
            arguments = []

            for argument in node.arguments:
                arguments.append(self.evaluate(argument, env))

            start_time = time.time()

            try:
                enforce_builtin_policy(
                    name,
                    arguments,
                    node.line,
                    node.col,
                )
                result = builtin(arguments, self, node.line, node.col)

                duration_ms = int(
                    (time.time() - start_time) * 1000
                )

                details = self.build_builtin_log_details(
                      name,
                      arguments,
                      result
                    )

                self.emit_log({
                    "type": "builtin_call",
                    "step": self.current_step or name,
                    "name": name,
                    "message": f"{name} completed",
                    "status": "success",
                    "line": node.line,
                    "col": node.col,
                    "args": details["args"],
                    "result_summary": details["result_summary"],
                    "duration_ms": duration_ms,
                    "timestamp": time.time(),
                })

                return result

            except FlowRuntimeError as error:

                duration_ms = int(
                    (time.time() - start_time) * 1000
                )

                details = self.build_builtin_log_details(
                    name,
                    arguments,
                    None
                )

                self.emit_log({
                    "type": "builtin_call",
                    "step": self.current_step or name,
                    "name": name,
                    "message": f"{name} failed: {error.message}",
                    "status": "failed",
                    "line": node.line,
                    "col": node.col,
                    "args": details["args"],
                    "result_summary": details["result_summary"],
                    "duration_ms": duration_ms,
                    "timestamp": time.time(),
                })

    
                raise

          # Check user-defined tasks
        task = self.tasks.get(name)

        if task is None:
            raise FlowRuntimeError(
                f"Undefined task '{name}'",
                node.line,
                node.col,
            )

        if len(node.arguments) != len(task.params):
            raise FlowRuntimeError(
                f"Task '{name}' expects {len(task.params)} argument(s), "
                f"but got {len(node.arguments)}",
                node.line,
                node.col,
            )

        arguments = []

        for argument in node.arguments:
            arguments.append(self.evaluate(argument, env))

        task_env = Environment(parent=self.globals)

        for parameter, argument in zip(task.params, arguments):
            task_env.define(parameter.name, argument)

        try:
            self.execute_block(task.body, task_env)
        except ReturnSignal as r:
            return r.value

        return None
#---------------- statement execution -----------------------------
    def consume_statement_budget(self, node):
        self.executed_statements += 1

        if self.executed_statements > self.max_statements:
            raise FlowRuntimeError(
                f"Execution exceeded maximum of {self.max_statements} statements.",
                getattr(node, "line", 0),
                getattr(node, "col", 0),
            )
    
    def execute(self, stmt, env: Environment):
        """Dispatch to the correct exec_* method based on statement type."""

        self.consume_statement_budget(stmt)

        method_name = f"exec_{type(stmt).__name__}"
        method = getattr(self, method_name, None)

        if method is None:
            raise FlowRuntimeError(
                f"No executor for statement type {type(stmt).__name__}",
                getattr(stmt, "line", 0),
                getattr(stmt, "col", 0),
            )

        return method(stmt, env)
    
    def execute_block(self, statements: list, env: Environment):
            """Execute a list of statements in a given environment."""
            for stmt in statements:
                self.execute(stmt, env)    
    
    def exec_LetStmt(self, stmt, env: Environment):
            value = self.evaluate(stmt.value, env)
            env.define(stmt.name, value)       

    def exec_AssignStmt(self, stmt, env: Environment):
        # Evaluate the right-hand side, then update the existing variable.
        value = self.evaluate(stmt.value, env)
        env.assign(stmt.target.name, value, stmt.line, stmt.col)        

    def exec_IfStmt(self, stmt, env: Environment):
        condition = self.evaluate(stmt.condition, env)

        if bool(condition):
            child_env = Environment(parent=env)
            self.execute_block(stmt.then_branch, child_env)

        elif stmt.else_branch is not None:
            child_env = Environment(parent=env)
            self.execute_block(stmt.else_branch, child_env) 

    def exec_WhileStmt(self, stmt, env: Environment):
        while bool(self.evaluate(stmt.condition, env)):
            self.consume_statement_budget(stmt)

            child_env = Environment(parent=env)
            self.execute_block(stmt.body, child_env)

    def exec_ForStmt(self, stmt, env: Environment):
        iterable = self.evaluate(stmt.iterable, env)

        if not isinstance(iterable, list):
            raise FlowRuntimeError(
                "For loop can only iterate over a list.",
                stmt.line,
                stmt.col,
            )

        for element in iterable:
            self.consume_statement_budget(stmt)

            child_env = Environment(parent=env)
            child_env.define(stmt.variable, element)
            self.execute_block(stmt.body, child_env)

    def exec_ReturnStmt(self, stmt, env: Environment):
        value = self.evaluate(stmt.value, env) if stmt.value is not None else None
        raise ReturnSignal(value)        

    def exec_ExprStmt(self, stmt, env: Environment):
     self.evaluate(stmt.expression, env)

    def exec_Program(self, node, env: Environment):
        for flow in node.flows:
            return self.execute(flow, env)
        return None

    def exec_FlowDef(self, node, env: Environment):
        try:
            for item in node.body:
                if isinstance(item, TaskDef):
                    self.tasks[item.name] = item

                elif isinstance(item, StepDef):
                    try:
                        self.execute_block(item.body, env)

                    except FlowRuntimeError:
                        if item.on_fail is not None:
                            self.execute_block(item.on_fail.body, env)
                        else:
                            raise

                else:
                    self.execute(item, env)

        except ReturnSignal as r:
            return r.value

        return None
 #------------------- flow execution---------------- 
    def execute_step(self, item, flow_env):
        step_start_time = time.perf_counter()

        self.emit_log({
            "type": "step",
            "step": item.label,
            "attempt": None,
            "message": "Step started",
            "status": "started",
            "line": item.line,
            "col": item.col,
            "timestamp": time.time(),
        })

        try:
            outcome = self.execute_step_with_retry(
                item, flow_env
            )

            if outcome not in ("success", "recovered"):
                raise RuntimeError(
                    "Unexpected step execution outcome."
                )

        except FlowRuntimeError as error:
            self.emit_log({
                "type": "step",
                "step": item.label,
                "attempt": None,
                "message": f"Step failed: {error.message}",
                "status": "failed",
                "line": error.line,
                "col": error.col,
                "duration_ms": int(
                    (time.perf_counter() - step_start_time) * 1000
                ),
                "event_metadata": {
                    "error_type": "SCRIPT_ERROR",
                    "exception_type": type(error).__name__,
                },
                "timestamp": time.time(),
            })

            raise

        except Exception as error:
            self.emit_log({
                "type": "step",
                "step": item.label,
                "attempt": None,
                "message": "Step failed due to an internal error",
                "status": "failed",
                "line": item.line,
                "col": item.col,
                "duration_ms": int(
                    (time.perf_counter() - step_start_time) * 1000
                ),
                "event_metadata": {
                    "error_type": "SYSTEM_ERROR",
                    "exception_type": type(error).__name__,
                },
                "timestamp": time.time(),
            })

            raise

        else:
            self.emit_log({
                "type": "step",
                "step": item.label,
                "attempt": None,
                "message": (
                    "Step completed"
                    if outcome == "success"
                    else "Step recovered"
                ),
                "status": outcome,
                "line": item.line,
                "col": item.col,
                "duration_ms": int(
                    (time.perf_counter() - step_start_time) * 1000
                ),
                "timestamp": time.time(),
            })

    def execute_step_with_retry(self, item, flow_env):
        retries_allowed = 0
        retries_used = 0

        while True:
            self.current_attempt = retries_used + 1
            attempt_start_time = time.perf_counter()

            self.emit_log({
                "type": "attempt",
                "step": item.label,
                "message": f"Attempt {self.current_attempt} started",
                "status": "started",
                "line": item.line,
                "col": item.col,
                "timestamp": time.time(),
            })

            step_env = Environment(parent=flow_env)

            try:
                self.execute_block(item.body, step_env)

                duration_ms = int(
                    (time.perf_counter() - attempt_start_time) * 1000
                )

                self.emit_log({
                    "type": "attempt",
                    "step": item.label,
                    "message": f"Attempt {self.current_attempt} completed",
                    "status": "success",
                    "line": item.line,
                    "col": item.col,
                    "duration_ms": duration_ms,
                    "timestamp": time.time(),
                })

                return "success"

            except FlowRuntimeError as error:

                self.emit_log({
                    "type": "attempt",
                    "step": item.label,
                    "message": (
                        f"Attempt {self.current_attempt} failed: {error.message}"
                    ),
                    "status": "failed",
                    "line": item.line,
                    "col": item.col,
                    "duration_ms": int(
                        (time.perf_counter() - attempt_start_time) * 1000
                    ),
                    "timestamp": time.time(),
                })
                if self.executed_statements > self.max_statements:
                    raise

                if item.on_fail is None:
                    raise

                fail_env = Environment(parent=flow_env)

                previous_state = self.in_on_fail
                self.in_on_fail = True

                try:
                    self.execute_block(item.on_fail.body, fail_env)

                    # No retry requested: preserve existing recovery behavior.
                    return "recovered"

                except RetrySignal as signal:

                    if retries_used == 0:
                        retries_allowed = signal.attempts

                    if retries_used >= retries_allowed:
                        # Retry limit reached. Run on_fail one final time.
                        self.in_on_fail = previous_state
                        self.run_final_on_fail(item, flow_env)
                        return "recovered"

                finally:
                    self.in_on_fail = previous_state

                delay = min(2 ** retries_used, 30)

                self.emit_log({
                    "type": "retry",
                    "step": item.label,
                    "message": f"Retrying after failure: {error.message}",
                    "status": "retrying",
                    "event_metadata": {
                        "next_attempt": self.current_attempt + 1,
                        "max_retries": retries_allowed,
                        "delay_seconds": delay,
                    },
                    "timestamp": time.time(),
                })

                time.sleep(delay)
                retries_used += 1   

            except Exception as error:
                self.emit_log({
                    "type": "attempt",
                    "step": item.label,
                    "message": (
                        f"Attempt {self.current_attempt} failed "
                        "due to an internal error"
                    ),
                    "status": "failed",
                    "line": item.line,
                    "col": item.col,
                    "duration_ms": int(
                        (time.perf_counter() - attempt_start_time) * 1000
                    ),
                    "event_metadata": {
                        "error_type": "SYSTEM_ERROR",
                        "exception_type": type(error).__name__,
                    },
                    "timestamp": time.time(),
                })

                raise    


    def run_final_on_fail(self, item, flow_env):
        fail_env = Environment(parent=flow_env)

        previous_state = self.in_on_fail
        previous_disabled = self.retry_disabled

        self.in_on_fail = True
        self.retry_disabled = True

        try:
            self.execute_block(item.on_fail.body, fail_env)


        finally:
            self.in_on_fail = previous_state
            self.retry_disabled = previous_disabled            

    def run(self, program):
        """Execute all flows in the program in order."""
        self.executed_statements = 0
        self.emitted_log_events = 0
        self.step_counter = 0
        self.current_step_index = None
        self.current_step = None
        self.current_attempt = None

        if not program.flows:
            raise FlowRuntimeError(
                "No flow found in program.",
                0,
                0,
            )

        for flow in program.flows:

            # Tasks belong to the current flow.
            self.tasks.clear()

            # Register all tasks defined in this flow.
            for item in flow.body:
                if isinstance(item, TaskDef):
                    self.tasks[item.name] = item

            # Environment shared by the current flow.
            flow_env = Environment(parent=self.globals)

            # Execute everything in the flow in source order.
            for item in flow.body:

                # Task definitions are registered above,
                # but are not executed as statements.
                if isinstance(item, TaskDef):
                    continue

                # Steps get their own child scope.
                if isinstance(item, StepDef):
                    self.step_counter += 1
                    self.current_step_index = self.step_counter
                    self.current_step = item.label

                    try:
                        self.execute_step(item, flow_env)

                    finally:
                        self.current_step = None
                        self.current_step_index = None
                        self.current_attempt = None
                else:
                    self.execute(item, flow_env)


    def build_builtin_log_details(self, name, arguments, result):
        if name == "log":
            return {
                "args": {
                    "message": result.get("message") if isinstance(result, dict) else None
                },
                "result_summary": {
                    "success": result.get("success") if isinstance(result, dict) else None,
                    "truncated": result.get("truncated") if isinstance(result, dict) else None,
                },
            }

        if name == "print":
            return {
                "args": {
                    "values": arguments
                },
                "result_summary": None,
            }

        if name in {
            "http_get",
            "http_post",
            "http_put",
            "http_patch",
            "http_delete",
        }:
            return {
                "args": {
                    "url": sanitize_url(
                    arguments[0] if arguments else None
                    ),
                    "method": name.removeprefix("http_").upper(),
                },
                "result_summary": {
                    "status": result.get("status") if isinstance(result, dict) else None,
                    "response_size": self.get_response_size(result),
                },
            }

        if name == "db_query":
            return {
                "args": {
                    "operation": "query",
                },
                "result_summary": {
                    "success": result.get("success") if isinstance(result, dict) else None,
                    "row_count": (
                        len(result["rows"])
                        if isinstance(result, dict)
                        and isinstance(result.get("rows"), list)
                        else 0
),
                },
            }

        if name == "db_insert":
            return {
                "args": {
                    "table": arguments[0] if arguments else None,
                    "record_fields": (
                        list(arguments[1].keys())
                        if len(arguments) > 1
                        and isinstance(arguments[1], dict)
                        else None
                    ),
},
                "result_summary": {
                    "success": result.get("success") if isinstance(result, dict) else None,
                    "operation": result.get("operation") if isinstance(result, dict) else None,
                },
            }

        if name == "db_update":
            return {
                "args": {
                    "table": arguments[0] if arguments else None,
                    "update_fields": (
                        list(arguments[2].keys())
                        if len(arguments) > 2
                        and isinstance(arguments[2], dict)
                        else None
                    ),
},
                "result_summary": {
                    "success": result.get("success") if isinstance(result, dict) else None,
                    "operation": result.get("operation") if isinstance(result, dict) else None,
                },
            }

        if name == "db_delete":
            return {
                "args": {
                   "table": arguments[0] if arguments else None,
},
                "result_summary": {
                    "success": result.get("success") if isinstance(result, dict) else None,
                    "operation": result.get("operation") if isinstance(result, dict) else None,
                },
            }

        if name == "publish_event":
            return {
               "args": {
                 "channel": arguments[0] if arguments else None,
},
                "result_summary": {
                    "success": result.get("success") if isinstance(result, dict) else None,
                    "operation": result.get("operation") if isinstance(result, dict) else None,
                },
            }

        if name == "notify":
            return {
              "args": {
                "message_length": (
                    len(arguments[0])
                    if arguments
                    and isinstance(arguments[0], str)
                    else None
                ),
},
                "result_summary": {
                    "success": result.get("success") if isinstance(result, dict) else None,
                    "operation": result.get("operation") if isinstance(result, dict) else None,
                },
            }

        if name == "wait":
            return {
                "args": {
                    "seconds": arguments[0] if arguments else None,
                },
                "result_summary": {
                    "success": result.get("success")
                    if isinstance(result, dict) else None,
                    "seconds": result.get("seconds")
                    if isinstance(result, dict) else None,
                },
            }

        if name == "retry":
            return {
                "args": {
                    "attempts": arguments[0] if arguments else None,
                },
                "result_summary": {
                    "success": result.get("success") if isinstance(result, dict) else None,
                    "attempts": result.get("attempts") if isinstance(result, dict) else None,
                },
            }

        return {
            "args": {
                "argument_count": len(arguments),
            },
            "result_summary": {
                "type": type(result).__name__,
            },
}

    def get_response_size(self, result):
        if not isinstance(result, dict):
            return None

        body = result.get("body")

        if body is None:
            return 0

        return len(str(body))

    def summarize_result(self, result):
        if result is None:
            return None

        if isinstance(result, dict):
            summary = {}

            for key in (
                "status_code",
                "status",
                "row_count",
                "affected_rows",
                "response_size",
            ):
                if key in result:
                    summary[key] = result[key]

            if isinstance(result.get("rows"), list):
                summary.setdefault(
                    "row_count",
                    len(result["rows"]),
                )        

            return summary or {
                "type": "dict"
            }

        if isinstance(result, list):
            return {
                "type": "list",
                "count": len(result),
            }

        return {
            "type": type(result).__name__
        }
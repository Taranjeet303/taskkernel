# FlowScript Language Specification

**Platform:** TaskKernel  
**Language:** FlowScript  
**File Extension:** `.flow`  
**Current Version:** 1.0 (Draft)  
**Status:** Under Development

---

## Table of Contents

1. Introduction
2. Language Overview
3. Lexical Structure
4. Data Types
5. Variables
6. Operators
7. Expressions
8. Statements
9. Blocks
10. Control Flow
11. Tasks
12. Built-in Functions
13. Runtime Model
14. Program Structure
15. Formal Grammar (EBNF)
16. Error Handling
17. Unsupported Features
18. Complete Examples
19. Conclusion

---

## 1. Introduction

FlowScript is a domain-specific scripting language (DSL) designed for defining backend automation workflows. It serves as the scripting language for TaskKernel, a backend workflow execution platform that interprets and executes workflow scripts against backend services such as HTTP APIs, databases, Redis messaging, and notification systems.

Unlike general-purpose programming languages, FlowScript focuses on workflow orchestration rather than application development. The language provides a concise syntax for describing backend operations, control flow, and reusable tasks without requiring large amounts of boilerplate code.

FlowScript is intentionally designed to remain small, readable, and predictable. Version 1.0 includes only the language constructs required for backend workflow execution and intentionally excludes features unrelated to its primary purpose.

This document defines the syntax, language rules, execution model, and built-in functionality available in FlowScript Version 1.0. It describes the current self-hosted runtime; deployment-specific restrictions are separate from the language itself. Examples that depend on external services assume the relevant services and configuration are available. Unless shown as a complete `flow`, examples are fragments to be placed inside a suitable workflow.

### Design Goals

- Provide a readable language for backend workflow automation.
- Minimize repetitive orchestration code.
- Offer built-in support for common backend operations.
- Keep the language intentionally small and easy to understand.
- Execute workflows through the TaskKernel runtime.

### Intended Use Cases

- Backend workflow automation
- API orchestration
- Database operations
- Background task execution
- Publishing workflow events for external subscribers

---

## 2. Language Overview

FlowScript is an interpreted, statement-based programming language designed specifically for backend workflow automation. A FlowScript program consists of one or more workflow definitions (`flow`) containing executable statements, reusable tasks, and workflow steps.

Each `.flow` file is parsed and executed by the TaskKernel runtime. During execution, the runtime evaluates statements sequentially while maintaining variable scope, execution state, and runtime metadata.

FlowScript includes built-in operations for interacting with backend infrastructure such as HTTP services, PostgreSQL databases, Redis, and notification providers. These operations are exposed as language-level functions, allowing workflow logic to remain concise and readable.

### Characteristics

- Interpreted language
- Statement-based execution
- Domain-specific language (DSL)
- Workflow-oriented design
- Built-in backend operations
- Block-based syntax using curly braces (`{}`)
- Designed to execute within the TaskKernel runtime

---

## 3. Lexical Structure

The lexical structure of FlowScript defines how source code is broken into individual tokens before parsing begins. During lexical analysis, the FlowScript lexer scans the source file from left to right and converts the input into a sequence of tokens such as keywords, identifiers, literals, operators, and punctuation symbols.

The lexer ignores spaces, tabs, carriage returns and comment text, but emits newline tokens because newlines participate in statement syntax. Each token produced by the lexer is later consumed by the parser to construct the program's Abstract Syntax Tree (AST).

---

### 3.1 Keywords

Keywords are reserved words that have predefined meanings within the language and cannot be used as identifiers.

#### Language Keywords

| Keyword | Description |
|----------|-------------|
| `flow` | Declares a workflow definition. |
| `task` | Declares a reusable task. |
| `step` | Declares a named workflow step. |
| `let` | Declares a variable. |
| `if` | Begins a conditional statement. |
| `else` | Specifies the alternative branch of a conditional statement. |
| `while` | Begins a while loop. |
| `for` | Begins a for loop. |
| `in` | Specifies the iterable used by a for loop. |
| `return` | Returns a value from a task. |
| `on_fail` | Defines failure handling for a workflow step. |
| `true` | Boolean literal representing logical true. |
| `false` | Boolean literal representing logical false. |
| `and` | Logical AND operator. |
| `or` | Logical OR operator. |
| `not` | Logical NOT operator. |

> Reserved keywords cannot be used as variable names, task names, or identifiers.

---

### 3.2 Identifiers

Identifiers are user-defined names used to reference variables, tasks, and workflow definitions.

#### Rules

- Must begin with an alphabetic character or an underscore (`_`). The lexer uses Python's Unicode-aware `isalpha()` and `isalnum()` checks; ASCII letters and digits are recommended for portability.
- May contain letters, digits (`0-9`), and underscores.
- Are case-sensitive.
- Cannot be a reserved keyword.

#### Valid Identifiers

```flowscript
user
user_name
customer123
_api
processOrder
```

#### Invalid Identifiers

```flowscript
123user
flow
task
user-name
```

---

### 3.3 Literals

Literals represent constant values written directly in source code.

FlowScript Version 1.0 supports the following literal types:

| Literal Type | Example |
|---------------|---------|
| Number | `42`, `3.14` |
| String | `"Hello"` |
| Boolean | `true`, `false` |
| List | `[1, 2, 3]` |
| Record | `{ "name": "Alice" }` |

---

### 3.4 Operators

Operators are symbols or keywords used to perform arithmetic, comparison, logical, and assignment operations.

The complete list of supported operators is defined in **Section 6 – Operators**.

---

### 3.5 Delimiters

FlowScript uses the following punctuation symbols to separate and organize language constructs.

| Symbol | Purpose |
|---------|----------|
| `(` `)` | Function calls and grouped expressions |
| `{` `}` | Blocks and record literals |
| `[` `]` | List literals |
| `,` | Separates parameters and list elements |
| `:` | Type annotations and record key-value pairs |
| `=` | Variable assignment |
| `.` | Record member access |

---

### 3.6 Comments

Single-line comments begin with the `#` character.

Everything following `#` until the end of the current line is ignored by the lexer.

#### Example

```flowscript
# Create a new user

let username = "Alice"
```

FlowScript Version 1.0 does not support multi-line comments.

---

### 3.7 Whitespace

Whitespace includes spaces, tabs, and newline characters.

Spaces, tabs and carriage returns are ignored outside strings; newlines are significant. Simple statements (`let`, assignment, `return`, expression statements) require a terminating newline, including before a closing brace. A final newline after the last flow's closing brace is optional. Blank lines are allowed inside blocks and between flows; currently, a leading newline (including one after a standalone comment) before the first `flow` is not accepted.

Lists and records allow newlines after their opening delimiter, after commas and before the closing delimiter. Function argument lists and task parameter lists do not support arbitrary newlines between arguments or parameters. Semicolons are not statement separators.

---

## 4. Data Types

FlowScript is a statically recognizable, dynamically evaluated language that supports a small set of built-in data types required for backend workflow automation. These types are sufficient for representing values commonly encountered while interacting with APIs, databases, and workflow metadata.

Version 1.0 supports five built-in data types.

---

### 4.1 Number

The `Number` type represents numeric values. Both integer and decimal literals belong to the conceptual `Number` category; internally integers and decimals are represented as Python `int` and `float` respectively. Some operations, such as `retry()`, require an integer. Boolean values are excluded from numeric arithmetic; division produces a floating-point result.

#### Examples

```flowscript
let age: Number = 25

let price: Number = 199.99

let retries: Number = 3
```

#### Supported Operations

- Addition (`+`)
- Subtraction (`-`)
- Multiplication (`*`)
- Division (`/`)
- Comparison (`==`, `!=`, `<`, `>`, `<=`, `>=`)

---

### 4.2 String

The `String` type represents textual data enclosed within double quotation marks. The lexer reads characters literally until the next double quote; escape sequences (including escaped double quotes) are not interpreted.

#### Examples

```flowscript
let username: String = "Alice"

let message: String = "Workflow completed"

let endpoint: String = "https://jsonplaceholder.typicode.com/users"
```

#### Supported Operations

- Assignment
- Equality comparison
- String concatenation using `+`

---

### 4.3 Boolean

The `Boolean` type represents logical values.

FlowScript supports two boolean literals:

- `true`
- `false`

#### Examples

```flowscript
let success: Boolean = true

let authenticated: Boolean = false
```

Boolean values are commonly used in conditional statements and logical expressions.

---

### 4.4 List

The `List` type represents an ordered collection of values.

Lists may contain zero or more elements.

#### Examples

```flowscript
let numbers: List = [1, 2, 3]

let users: List = ["Alice", "Bob", "Charlie"]

let empty: List = []
```

Lists are primarily intended for iteration using `for` loops. Indexing, slicing and list mutation syntax are not supported.

---

### 4.5 Record

The `Record` type represents a collection of key-value pairs.

Records are commonly used to represent structured data returned from APIs or database operations.

#### Examples

```flowscript
let user: Record = {

    "id": 1,

    "name": "Alice",

    "active": true

}
```

Record literal keys must be double-quoted strings. Values may contain any supported FlowScript data type. Repeated keys overwrite earlier entries in the literal. Records support read-only member access using dot notation (see Section 7.10); direct member assignment is not supported.

---

### Type Annotations

Variable declarations may optionally include a type annotation.

Type annotations improve code readability. They are parsed and stored in the AST, but are not enforced by the interpreter. The parser accepts an identifier as a type name; it does not validate that name against a type registry.

#### Syntax

```flowscript
let username: String = "Alice"

let age: Number = 20

let enabled: Boolean = true
```

Type annotations are optional and informational in FlowScript Version 1.0. Variables and task parameters are dynamically evaluated.

---

### Summary

| Type | Description |
|------|-------------|
| `Number` | Numeric values |
| `String` | Text values |
| `Boolean` | Logical values |
| `List` | Ordered collection of values |
| `Record` | Key-value structured data |

---

## 5. Variables

Variables are used to store values that can be referenced and modified throughout the execution of a workflow. Each variable is identified by a name (identifier) within an environment and may optionally include a type annotation.

Variables are declared using the `let` keyword.

---

### Declaration

A variable declaration binds a name in the current environment and assigns it an initial value. Redeclaring an existing name in the same environment replaces its value.

#### Syntax

```flowscript
let identifier = expression

let identifier: Type = expression
```

#### Examples

```flowscript
let username = "Alice"

let age: Number = 25

let active: Boolean = true

let users: List = []

let profile: Record = {}
```

---

### Assignment

After declaration, an existing variable may be assigned a new value using the assignment operator (`=`).

#### Syntax

```flowscript
identifier = expression
```

#### Example

```flowscript
let retries = 1

retries = retries + 1
```

Assignment updates the value stored in the variable without creating a new variable.

---

### Scope

Variables are visible in their own environment and its descendant environments. A declaration creates or replaces a binding in the current environment; it can shadow an outer variable. Assignment searches the current environment and then its parent chain for the nearest existing binding. A local declaration in a nested block is not visible to its parent.

Flow-level variables are visible to steps and their nested blocks. User-defined tasks instead receive an environment whose parent is the interpreter's global environment; they do not inherit the caller's local variables or the flow-level environment. Pass values explicitly as task arguments. An `on_fail` handler receives a separate child environment of the flow, not the failed step's local environment.

#### Example

```flowscript
let message = "Start"

if true {

    let status = "Running"

}

log(message)

log(status)    # Invalid
```

In the example above, `message` remains accessible after the `if` block, while `status` is limited to the scope in which it was declared.

---

### Naming Rules

Variable names must follow the identifier rules defined in **Section 3.2 – Identifiers**.

Examples of valid variable names:

```flowscript
username

retry_count

user1

_api
```

Examples of invalid variable names:

```flowscript
1user

flow

task

user-name
```

---

### Type Annotations

FlowScript supports optional type annotations.

When present, a type annotation documents the expected type. The runtime does not check the declared type against the assigned value; reassignment may also change the value's type.

#### Example

```flowscript
let username: String = "Alice"

let age: Number = 20

let success: Boolean = true

let users: List = []

let record: Record = {}
```

Type annotations are optional and informational in FlowScript Version 1.0. Variables and task parameters are dynamically evaluated.

---

### Best Practices

- Use descriptive variable names.
- Keep variable scope as small as possible.
- Use type annotations where they improve readability.
- Avoid reusing variable names within the same scope.

---

---

## 6. Operators

Operators perform arithmetic, comparison, logical, and assignment operations on values. FlowScript Version 1.0 provides a small set of operators required for backend workflow automation.

---

### 6.1 Arithmetic Operators

Arithmetic operators are used with numeric values (excluding Booleans). `+` also concatenates two strings; mixed string/number addition and other nonnumeric arithmetic are rejected. Division by zero raises a runtime error.

| Operator | Description | Example |
|----------|-------------|---------|
| `+` | Addition | `a + b` |
| `-` | Subtraction | `a - b` |
| `*` | Multiplication | `a * b` |
| `/` | Division | `a / b` |

#### Example

```flowscript
let total = price + tax

let average = total / count

let retries = retries + 1
```

---

### 6.2 Comparison Operators

Comparison operators compare two values and produce a Boolean result. `==` and `!=` use the underlying value equality rules (including cross-type equality such as `true == 1`). Ordering comparisons (`<`, `>`, `<=`, `>=`) require numeric operands, excluding Booleans.

| Operator | Description |
|----------|-------------|
| `==` | Equal to |
| `!=` | Not equal to |
| `<` | Less than |
| `>` | Greater than |
| `<=` | Less than or equal to |
| `>=` | Greater than or equal to |

#### Example

```flowscript
if retries > 3 {

    log("Maximum retries reached")

}
```

---

### 6.3 Logical Operators

Logical operators use truthiness and always return a Boolean. `and` and `or` short-circuit: the right operand is evaluated only if needed. `not` negates the operand's truthiness.

| Operator | Description |
|----------|-------------|
| `and` | Logical AND |
| `or` | Logical OR |
| `not` | Logical NOT |

#### Example

```flowscript
if authenticated and verified {

    notify("Access granted")

}
```

---

### 6.4 Assignment Operator

The assignment operator (`=`) assigns the result of an expression to a variable.

#### Example

```flowscript
let retries = 1

retries = retries + 1
```

The assignment operator updates the value stored in an existing variable.

---

### Operator Precedence

FlowScript evaluates expressions according to the following precedence (highest to lowest):

| Precedence | Operators |
|------------|-----------|
| Highest | Function calls `()`, member access `.` |
| | `not`, unary `-` |
| | `*`, `/` |
| | `+`, `-` |
| | `<`, `>`, `<=`, `>=` |
| | `==`, `!=` |
| | `and` |
| Lowest | `or` |

Parentheses may be used to explicitly control evaluation order.

#### Example

```flowscript
let result = (price + tax) * quantity
```

---

---

## 7. Expressions

An expression is a combination of values, variables, operators, or function calls that evaluates to a single result.

Expressions are commonly used in variable declarations, assignments, conditional statements, loop conditions, function arguments, and return statements.

---

### 7.1 Literal Expressions

A literal expression consists of a single literal value.

#### Examples

```flowscript
42

3.14

"Hello"

true

[1, 2, 3]

{
    "name": "Alice"
}
```

---

### 7.2 Variable Expressions

A variable expression evaluates to the value currently stored in a variable.

#### Example

```flowscript
let retries = 3

retries
```

---

### 7.3 Arithmetic Expressions

Arithmetic expressions combine numeric values using arithmetic operators.

#### Examples

```flowscript
price + tax

total - discount

quantity * price

total / count
```

Parentheses may be used to control evaluation order.

```flowscript
(price + tax) * quantity
```

---

### 7.4 Comparison Expressions

Comparison expressions compare two values and evaluate to a Boolean result.

#### Examples

```flowscript
status == 200

retries < 3

count >= limit
```

---

### 7.5 Logical Expressions

Logical expressions combine values using logical operators and the truthiness rules in Section 10.

#### Examples

```flowscript
authenticated and verified

retries < 3 or force_retry

not success
```

Logical expressions evaluate to either `true` or `false`.

---

### 7.6 Function Call Expressions

Calling a task or built-in function is itself an expression.

The return value of the function becomes the value of the expression. Supported call targets are named built-ins and named tasks; functions are not first-class values and method calls are not supported. The parser currently accepts some other call targets which the interpreter cannot execute reliably.

#### Examples

```flowscript
http_get("https://jsonplaceholder.typicode.com/users")

db_query("SELECT * FROM users")

notify("Workflow completed")
```

Function calls may also appear within larger expressions.

```flowscript
let response = http_get("https://jsonplaceholder.typicode.com/users")

let success = response.status == 200
```

---

### 7.7 List Expressions

List expressions create ordered collections of values.

#### Examples

```flowscript
[]

[1, 2, 3]

["Alice", "Bob", "Charlie"]
```

Lists may contain any supported FlowScript values.

---

### 7.8 Record Expressions

Record expressions create key-value collections.

#### Example

```flowscript
{
    "name": "Alice",
    "age": 20,
    "active": true
}
```

Record values may contain any supported FlowScript data type. The member name following a dot must be an identifier token, not a reserved keyword.

---

### 7.9 Parenthesized Expressions

Parentheses group expressions and explicitly control evaluation order.

#### Example

```flowscript
(price + tax) * quantity
```

---

### 7.10 Member Access

Use `record.member` to read a field from a record. Member access may be chained when intermediate values are records.

```flowscript
let user = {"profile": {"name": "Alice"}}
print(user.profile.name)
```

Accessing a missing member or applying member access to a non-record value raises a runtime error. Keys containing spaces or punctuation that cannot be expressed as identifiers cannot be accessed through dot notation.

---

### Expression Evaluation

Expressions are evaluated according to the operator precedence defined in **Section 6 – Operators**.

Complex expressions are evaluated recursively until a single value is produced.

---

## 8. Statements

A statement represents a single executable instruction in a FlowScript program. Within a workflow, zero or more statements may appear; they are executed sequentially by the TaskKernel runtime unless control flow modifies the execution order.

Each statement performs a specific action such as declaring a variable, assigning a value, invoking a task, or controlling workflow execution.

---

### 8.1 Variable Declaration Statement

A variable declaration binds a name in the current environment and assigns it an initial value. Redeclaring an existing name in the same environment replaces its value.

#### Syntax

```flowscript
let identifier = expression
```

#### Example

```flowscript
let retries = 3

let endpoint = "https://jsonplaceholder.typicode.com/users"

let response = http_get(endpoint)
```

---

### 8.2 Assignment Statement

An assignment statement updates the value stored in an existing variable.

#### Syntax

```flowscript
identifier = expression
```

#### Example

```flowscript
retries = retries + 1
```

The variable must already exist before it can be assigned a new value.

---

### 8.3 Task Call Statement

A task call executes either a user-defined task or a built-in function.

#### Examples

```flowscript
notify("Workflow started")

http_get("https://jsonplaceholder.typicode.com/users")

db_insert("users", user)
```

If the called task returns a value, it may be assigned to a variable.

```flowscript
let response = http_get("https://jsonplaceholder.typicode.com/users")
```

---

### 8.4 Return Statement

The `return` statement immediately exits the current task and optionally returns a value to the caller.

#### Syntax

```flowscript
return

return expression
```

#### Examples

```flowscript
return
```

```flowscript
return response
```

The supported use of `return` is inside a task definition, including nested blocks. It exits the task immediately. A bare `return` or a task that reaches its end without returning a value produces the runtime's no-value representation (`None`). The parser currently does not enforce task-only placement; using `return` directly in a flow or step is unsupported and may produce an internal error.

---

### 8.5 Conditional Statement

Conditional statements execute a block of code only when a specified condition evaluates to `true`.

FlowScript provides the following conditional statements:

- `if`
- `if ... else`

Conditional statements are described in detail in **Section 10 – Control Flow**.

---

### 8.6 Loop Statements

Loop statements repeatedly execute a block of code while a condition remains true or while iterating over a collection.

FlowScript supports:

- `while`
- `for`

Loop behavior is described in **Section 10 – Control Flow**.

---

### Statement Execution

Unless modified by control flow, statements are executed sequentially from top to bottom.

For example,

```flowscript
let response = http_get("https://jsonplaceholder.typicode.com/users")

log(response)

notify("Workflow completed")
```

The runtime executes these statements in the following order:

1. Perform the HTTP request.
2. Record the response in the workflow log.
3. Send the notification.

---

## 9. Blocks

A block is a group of zero or more statements enclosed within curly braces (`{}`).

Blocks are used to organize executable code and define the scope of variables declared within them.

FlowScript uses blocks to define workflow bodies, tasks, workflow steps, conditional statements, and loops.

---

### Block Syntax

```text
{
    statement
    statement
    statement
}
```

---

### Block Scope

Local variables are accessible in their declaring environment and descendant scopes, but not in parent environments or sibling blocks. Task and failure-handler environments follow the special rules in Section 5.

#### Example

```flowscript
let workflow_name = "User Import"

if true {

    let retries = 3

    log(retries)

}

log(workflow_name)
```

In the example above:

- `workflow_name` remains accessible after the `if` block.
- `retries` exists only within the `if` block.

---

### Nested Blocks

Blocks may be nested inside other blocks.

Each executed conditional or loop block creates its own child environment.

#### Example

```flowscript
flow user_sync {

    step "Fetch Users" {

        let retries = 0
        if retries < 3 {

            log("Retrying request")

        }

    }

}
```

Each nested block is executed within the context of its enclosing block.

---

### Block Usage

Blocks are used by the following language constructs:

| Construct | Purpose |
|-----------|---------|
| `flow` | Defines a workflow. |
| `task` | Defines a reusable task. |
| `step` | Groups related workflow operations. |
| `if` | Defines conditional execution. |
| `else` | Defines the alternative execution path. |
| `while` | Defines a conditional loop. |
| `for` | Defines an iteration block. |
| `on_fail` | Defines step-level failure handling. |

---

### Empty Blocks

A block may contain zero statements.

#### Example

```flowscript
step "Reserved for Future" {

}
```

Although valid, empty blocks are generally intended as placeholders during development.

---

## 10. Control Flow

Control flow statements determine the order in which statements are executed. By default, FlowScript executes statements sequentially from top to bottom. Control flow constructs allow workflows to make decisions and repeat operations based on runtime conditions.

FlowScript Version 1.0 provides the following control flow constructs:

- `if`
- `if ... else`
- `while`
- `for`

---

### 10.1 If Statement

The `if` statement executes a block only if its condition evaluates to `true`.

#### Syntax

```flowscript
if expression {

    ...

}
```

#### Example

```flowscript
if response.status == 200 {

    log("Request completed successfully")

}
```

If the condition evaluates to `false`, the block is skipped.

---

### 10.2 If-Else Statement

The `else` block provides an alternative execution path when the `if` condition evaluates to `false`.

#### Syntax

```flowscript
if expression {

    ...

}
else {

    ...

}
```

#### Example

```flowscript
if response.status == 200 {

    log("User imported successfully")

}
else {

    notify("User import failed")

}
```

Exactly one of the two blocks is executed.

---

### 10.3 While Loop

The `while` loop repeatedly executes a block as long as its condition evaluates to `true`.

#### Syntax

```flowscript
while expression {

    ...

}
```

#### Example

```flowscript
let retries = 0

while retries < 3 {

    http_get("https://jsonplaceholder.typicode.com/todos/1")

    retries = retries + 1

}
```

The loop condition is evaluated before each iteration.

If the condition is initially `false`, the loop body is not executed.

---

### 10.4 For Loop

The `for` loop iterates over every element in a list.

#### Syntax

```flowscript
for variable in expression {

    ...

}
```

#### Example

```flowscript
let users = ["Alice", "Bob", "Charlie"]

for user in users {

    log(user)

}
```

During each iteration, the loop variable is assigned the current element from the list.

---

### Nested Control Flow

Control flow statements may be nested inside one another.

#### Example

```flowscript
let users = [{"active": true, "email": "alice@example.com"}]

for user in users {

    if user.active {

        log(user.email)

    }

}
```

Nested control flow allows workflows to express more complex execution logic while maintaining readability.

---

### Notes

- Conditions use runtime truthiness: `false`, zero, empty strings, empty lists, empty records, and the internal no-value representation are false; other ordinary values are true.
- `for` accepts only lists. Each iteration of `for` or `while` receives a fresh child environment.
- Loops execute until the condition or iterable is exhausted, or execution fails or exceeds a runtime limit. The default self-hosted statement budget is 100,000; it includes executed statements and loop iterations.
- Variables declared inside a control flow block are scoped to that block.
- Control flow constructs may contain any valid FlowScript statements.

---

## 11. Tasks

Tasks define reusable units of executable logic within a workflow. A task may accept zero or more parameters, execute a sequence of statements, and optionally return a value.

Unlike general-purpose programming languages that define reusable logic using functions, FlowScript uses the `task` keyword to emphasize that reusable units represent backend operations performed within a workflow.

Tasks are declared inside a `flow` definition and may be invoked from any step or other task within the same workflow.

---

### Task Declaration

Tasks are declared using the `task` keyword followed by a name. Use distinct task names within a flow; currently, a later definition of the same name replaces an earlier one.

#### Syntax

```flowscript
task task_name(parameters) {

    ...

}
```

#### Example

```flowscript
task fetch_users() {

    let response = http_get("https://jsonplaceholder.typicode.com/users")

    return response

}
```

---

### Parameters

Tasks may define zero or more parameters.

Parameters allow values to be passed into a task during execution.

#### Example

```flowscript
task send_notification(message: String) {
    notify(message)
}
```

Parameters behave like local variables in the task and its nested scopes. Optional parameter type annotations are accepted but not enforced. Callers must supply exactly the declared number of arguments. Duplicate parameter names should be avoided because later bindings overwrite earlier ones.

---

### Calling a Task

Tasks are invoked by their name followed by parentheses.

Arguments supplied during the call are assigned to the task's parameters.

#### Example

```flowscript
task create_user(email) {

    let result = db_insert("users", {

        "email": email

    })

    return result

}

let user = create_user("alice@example.com")
```

---

### Return Values

A task may optionally return a value using the `return` statement.

The returned value becomes the result of the task call.

#### Example

```flowscript
task fetch_status() {

    return http_get("https://jsonplaceholder.typicode.com/todos/1")

}

let status = fetch_status()
```

If no value is returned, the task produces `None` internally. There is no FlowScript `null` or `None` literal.

---

### Task Scope

Tasks declared within a flow are available throughout that flow.

Variables declared inside a task remain local to that invocation and its nested scopes. Tasks do not inherit the calling step's or flow's local variables; pass the needed data as arguments. Tasks are pre-registered before any executable items in their flow run, so forward calls are allowed.

---

### Best Practices

- Keep tasks focused on a single responsibility.
- Use descriptive task names.
- Return values when task results are needed by subsequent workflow steps.
- Avoid placing unrelated operations within the same task.

---

## 12. Built-in Functions

FlowScript provides 15 built-in functions implemented by the TaskKernel runtime. They do not require imports, but operations involving external services require the appropriate runtime configuration and access to those services.

> **Execution modes:** This section describes the full self-hosted language. The public playground permits only `print`, `log`, `wait`, `retry` and restricted `http_get`, with additional security and resource limits. See the [project README](README.md) and the [frontend documentation](frontend/README.md) for playground restrictions. Use `EXECUTION_MODE=self_hosted` for trusted, self-hosted workflows.

Built-ins are resolved before user-defined tasks. Their names should not be reused as task names; the current parser accepts such declarations, but calls still resolve to the built-in. Built-ins are not lexical keywords.

---

### 12.1 HTTP Operations

HTTP functions communicate with external HTTP services using complete absolute HTTP or HTTPS URLs. There is no configured base URL for relative paths.

| Function | Arguments |
|----------|-----------|
| `http_get(url)` | Non-empty URL string |
| `http_post(url, body)` | URL string and JSON-serializable body |
| `http_put(url, body)` | URL string and JSON-serializable body |
| `http_patch(url, body)` | URL string and JSON-serializable body |
| `http_delete(url)` | Non-empty URL string |

Each returns a record containing:

| Field | Meaning |
|-------|---------|
| `status` | HTTP status code |
| `body` | Parsed JSON when possible, otherwise response text |
| `url` | Response URL |
| `method` | HTTP method |

HTTP transport failures are reported as runtime errors. Non-2xx HTTP status codes are not automatically converted to runtime errors; workflows can inspect the status and decide how to proceed. Self-hosted requests configure a 10-second HTTP client timeout.

The examples use JSONPlaceholder as a demonstration API; write operations on that service are simulated rather than permanently stored.

```flowscript
let response = http_get("https://jsonplaceholder.typicode.com/users/1")
log(response.status)

http_post("https://jsonplaceholder.typicode.com/posts", {
    "title": "New post",
    "body": "Created by FlowScript",
    "userId": 1
})

http_put("https://jsonplaceholder.typicode.com/posts/1", {
    "title": "Updated post",
    "body": "Updated content",
    "userId": 1
})

http_patch("https://jsonplaceholder.typicode.com/posts/1", {
    "title": "Revised title"
})

http_delete("https://jsonplaceholder.typicode.com/posts/1")
```

---

### 12.2 Database Operations

Database functions use the database configured by `WORKFLOW_DB_URL`, which is distinct from TaskKernel's platform database configuration. The referenced tables and columns must exist in the workflow database.

| Function | Arguments |
|----------|-----------|
| `db_query(query)` | Non-empty SQL string for a statement returning rows |
| `db_insert(table, record)` | Table name and non-empty record of column values |
| `db_update(table, conditions, updates)` | Table name, non-empty equality conditions and non-empty update record |
| `db_delete(table, conditions)` | Table name and non-empty equality conditions |

Mutation operations validate column names against the reflected table, construct SQLAlchemy operations, and commit each operation using its own transaction. Multiple conditions are combined with AND. A step or retry is not a transaction encompassing all its database calls.

| Function | Returned record fields |
|----------|------------------------|
| `db_query` | `success`, `query`, `rows`, `row_count` |
| `db_insert` | `success`, `operation`, `table`, `record`, `inserted_id`, `row_count` |
| `db_update` | `success`, `operation`, `table`, `conditions`, `updates`, `row_count` |
| `db_delete` | `success`, `operation`, `table`, `conditions`, `row_count` |

Example (assumes a compatible `users` table in the configured workflow database):

```flowscript
let result = db_query("SELECT * FROM users")
let users = result.rows

db_insert("users", {
    "name": "Alice"
})

db_update("users", {"id": 1}, {
    "active": true
})

db_delete("users", {"id": 1})
```

Database operations are intended for trusted, self-hosted workflows. In particular, `db_query` executes supplied SQL; returning rows is a result requirement, not a read-only SQL security policy.

---

### 12.3 Event Operations

```flowscript
publish_event(channel, message)
```

Publishes a JSON-serializable message to a non-empty Redis Pub/Sub channel using the configured `REDIS_URL`.

```flowscript
let publication = publish_event("user.created", {
    "id": 1,
    "email": "alice@example.com"
})
log(publication.receiver_count)
```

Returns a record with `success`, `operation`, `channel`, `receiver_count` and `message`. The receiver count reports Redis subscribers reached by the publication; it is not confirmation that a subscriber processed the message. TaskKernel does not currently provide native event subscription or event-triggered workflow execution.

---

### 12.4 Notification Operations

```flowscript
notify(message)
```

Accepts exactly one non-empty string and sends it to configured Slack and/or Discord webhooks (`SLACK_WEBHOOK_URL`, `DISCORD_WEBHOOK_URL`). It does not accept an email address or select a recipient per call.

```flowscript
notify("Workflow completed successfully")
```

Returns no meaningful value. Missing configuration or a failed notification request produces a runtime error. If multiple providers are configured, a failure in one provider does not undo a successful delivery to another.

---

### 12.5 Runtime Functions

#### Print

```flowscript
print("Processed", 3, "records")
```

Accepts zero or more arguments and writes their textual representations to standard output. In the execution service, the interpreter also records a built-in call event with argument details. Returns no meaningful value.

#### Logging

```flowscript
let entry = log("Starting user synchronization")
```

Accepts exactly one value. Non-string values are converted to readable text. The message is limited to 10,000 characters and may be truncated. Emits a user-facing log event and returns a record containing `success`, `operation`, `message` and `truncated`.

#### Wait

```flowscript
let delay = wait(2)
```

Accepts a finite, non-negative numeric duration (not a Boolean), up to 300 seconds in self-hosted mode. Blocks execution for that duration and returns a record with `success`, `operation`, `seconds` and `duration_ms`.

#### Retry and failure recovery

```flowscript
flow retry_example {
    step "Operation" {
        let result = 1 / 0
    } on_fail {
        log("Operation failed")
        retry(2)
    }
    step "Complete" {
        print("Reached only after success or recovery")
    }
}
```

- `retry(attempts)` accepts exactly one integer from 0 to 10 in self-hosted mode and may be called only while an `on_fail` handler is executing.
- The argument is the number of **additional attempts**, not the total attempt count. `retry(2)` permits three attempts including the first.
- The first retry request establishes the budget. The delay between attempts is exponential (1, 2, 4, 8, 16 seconds, then capped at 30 seconds).
- `retry()` raises an internal `RetrySignal` rather than returning a value. Statements following the retry request in the handler are not executed on that attempt.
- Each retry executes the entire step in a fresh local environment. The failure handler also receives a fresh environment and cannot read variables local to the failed step.
- If an attempt succeeds, execution continues. If a failure handler returns normally without requesting another retry, the step is marked recovered.
- If the retry budget is exhausted, the failed attempt's runtime error propagates, and subsequent steps do not execute. `retry(0)` requests no additional attempts.
- External side effects and assignments to parent-scope variables are not automatically rolled back between attempts. Retried operations should be designed with this in mind.
- Statement-budget exhaustion and unexpected internal errors are not recoverable through ordinary step retry handling.

The example above deliberately fails on every attempt to demonstrate exhaustion.

---

### 12.6 Return values at a glance

| Built-ins | Result |
|-----------|--------|
| HTTP operations | Response record |
| Database operations | Result record |
| `publish_event()` | Publication record |
| `log()` | Logging result record |
| `wait()` | Wait result record |
| `notify()`, `print()` | Internal no-value representation (`None`) |
| `retry()` | Control-flow signal, not a normal return value |

Records can be assigned to variables and read using member access. Tasks and built-ins may be called as standalone expression statements when their return values are not needed.

---

## 13. Runtime Model

The TaskKernel runtime is responsible for executing FlowScript workflows. When a `.flow` script is submitted, the runtime processes the script through multiple execution stages before interacting with backend services.

Each workflow execution is isolated and maintains its own execution state, including variables, task calls, execution logs, and runtime metadata.

---

### Execution Lifecycle

A FlowScript workflow is executed in the following stages:

1. Source code is received by the TaskKernel execution service.
2. The lexer converts the source code into a sequence of tokens.
3. The parser validates the syntax and constructs an Abstract Syntax Tree (AST).
4. The interpreter traverses the AST and evaluates each statement.
5. Built-in operations interact with backend services through the TaskKernel runtime.
6. Execution logs and workflow metadata are recorded.
7. The workflow completes with either a successful result or an execution error.

---

### Execution State

During execution, the runtime maintains the current state of the workflow.

Execution state includes:

- Variable values
- Task execution context
- Current execution step
- Runtime metadata
- Execution status

In-memory variables, scopes and task context exist only for the lifetime of the execution. In the TaskKernel execution service, execution status, timestamps, error metadata and structured logs are persisted to PostgreSQL and can be retrieved after completion.

---

### Execution Order

Unless modified by control flow statements, FlowScript executes statements sequentially from top to bottom.

For example,

```flowscript
let response = http_get("https://jsonplaceholder.typicode.com/users")

log(response)

notify("Workflow completed")
```

Execution occurs in the following order:

1. Perform the HTTP request.
2. Record the response in the workflow log.
3. Send the notification.

---

### Runtime Responsibilities

The TaskKernel runtime is responsible for:

- Evaluating expressions
- Managing variable scope
- Executing tasks
- Executing built-in operations
- Recording execution logs
- Handling runtime errors
- Maintaining execution state

---

### Workflow Isolation

Each workflow execution is independent.

Variables, execution state, and runtime information created during one execution are not shared with other workflow executions.

This isolates interpreter-local state, not external side effects. Concurrent executions may interact with the same databases, APIs or Redis channels. Steps and retries are not automatically transactional across those services. Flows within one script have separate flow environments and task registries.

---

### Backend Integration

The runtime provides the implementation of all built-in operations supported by FlowScript.

Depending on the workflow, the runtime may interact with:

- HTTP services
- Relational databases
- Event systems
- Notification providers

FlowScript itself defines **what** should be executed, while the TaskKernel runtime determines **how** those operations are performed.

               FlowScript Source (.flow)
                         │
                         ▼
                      Lexer
                         │
                         ▼
                      Tokens
                         │
                         ▼
         Recursive Descent Parser
                         │
                         ▼
            Abstract Syntax Tree (AST)
                         │
                         ▼
             Tree-Walking Interpreter
                         │
                         ▼
                 TaskKernel Runtime
        ┌────────────┬────────────┬────────────┬────────────┐
        ▼            ▼            ▼            ▼
   HTTP Services  Database     Event System  Notifications

---

## 14. Program Structure

A FlowScript source file (`.flow`) defines one or more workflows. Each workflow serves as the top-level executable unit and contains reusable tasks, workflow steps, and executable statements.

The overall structure of a FlowScript program is designed to keep workflow logic organized, readable, and easy to maintain.

---

### General Structure

A workflow consists of the following components:

- A `flow` declaration.
- Zero or more task definitions.
- Zero or more workflow steps.
- Zero or more executable statements, either directly inside the flow or inside its steps.

The following illustrates the typical organization of a FlowScript program.

```flowscript
flow workflow_name {

    task reusable_task(parameters) {

        ...

    }

    step "Step Name" {

        ...

    }

    step "Another Step" {

        ...

    }

}
```

---

### Workflow

A `flow` represents the top-level executable unit of a FlowScript program.

Each workflow has a name. Distinct names are recommended for readability; uniqueness is not currently enforced. All flows in a file are executed in source order unless an unhandled error stops execution.

#### Example

```flowscript
flow user_import {

    ...

}
```

---

### Tasks

Tasks define reusable units of logic that may be invoked multiple times within the same workflow.

Task definitions may appear before or after their call sites within the same flow; the runtime registers all tasks before executing any flow items.

#### Example

```flowscript
task fetch_users() {

    return http_get("https://jsonplaceholder.typicode.com/users")

}
```

---

### Steps

Steps divide a workflow into logical execution stages.

Each step groups related operations and provides logical checkpoints for execution logging and debugging. These are not durable resume or rollback checkpoints.

#### Example

```flowscript
step "Fetch Users" {

    let users = fetch_users()

}
```

---

### Execution Order

When a workflow is executed, TaskKernel processes its contents in the following order:

1. The workflow is initialized.
2. Task definitions become available for invocation.
3. Flow-level statements and steps are executed in source order; task declarations are skipped after registration.
4. Each step executes in its own environment; its optional `on_fail` handler may recover or retry it.

---

### Recommended Organization

For improved readability, FlowScript programs should generally follow this structure:

1. Workflow declaration.
2. Task definitions.
3. Workflow steps.
4. Workflow completion.

Although formatting is flexible, maintaining a consistent structure improves readability and simplifies maintenance.

---

## 15. Formal Grammar (EBNF)

The following EBNF describes the token-level syntax recognized by the current recursive-descent parser. Spaces, tabs, carriage returns and comment text are discarded by the lexer, outside strings. Newlines remain explicit tokens. Runtime semantic restrictions (for example, where `return` may be used and which call targets are executable) are described separately.

```ebnf
program        := flow_def+ EOF

flow_def       := "flow" IDENTIFIER "{" NL*
                   ((step_def | task_def | statement) NL*)*
                   "}" NL*

step_def       := "step" STRING block on_fail_clause?
task_def       := "task" IDENTIFIER "(" params? ")" block
on_fail_clause := "on_fail" block

statement      := NL* (let_stmt
                 | assign_stmt
                 | if_stmt
                 | while_stmt
                 | for_stmt
                 | return_stmt
                 | expr_stmt)

let_stmt       := "let" IDENTIFIER (":" IDENTIFIER)? "=" expression NL
assign_stmt    := IDENTIFIER "=" expression NL
if_stmt        := "if" expression block ("else" block)?
while_stmt     := "while" expression block
for_stmt       := "for" IDENTIFIER "in" expression block
return_stmt    := "return" expression? NL
expr_stmt      := expression NL
block          := "{" NL* (statement NL*)* "}" NL*

expression     := logical_or
logical_or     := logical_and ("or" logical_and)*
logical_and    := equality ("and" equality)*
equality       := comparison (("==" | "!=") comparison)*
comparison     := term (("<" | ">" | "<=" | ">=") term)*
term           := factor (("+" | "-") factor)*
factor         := unary (("*" | "/") unary)*
unary          := ("not" | "-") unary | call
call           := primary (("." IDENTIFIER) | ("(" arguments? ")"))*

primary        := NUMBER | STRING | "true" | "false" | IDENTIFIER
                 | "(" expression ")" | list_literal | record_literal

arguments      := expression ("," expression)*

list_literal   := "[" NL* (expression ("," NL* expression)*)? NL* "]"
record_literal := "{" NL* (field ("," NL* field)*)? NL* "}"
field          := STRING ":" expression

params         := param ("," param)*
param          := IDENTIFIER (":" IDENTIFIER)?

IDENTIFIER     := (LETTER | "_") (ALNUM | "_")*
NUMBER         := DIGIT+ ("." DIGIT+)?
STRING         := '"' (any character except '"')* '"'
COMMENT        := "#" (any character except NL)*
NL             := newline token
EOF            := end-of-input token
```

`LETTER`, `ALNUM` and `DIGIT` represent the lexer character classifications (`isalpha()`, `isalnum()` and `isdigit()` respectively); these checks are Unicode-aware. Numeric literals must also be convertible to Python numeric values. Reserved keywords are emitted as keyword tokens, not identifiers.

Important parser details:

- The lexer emits a newline after a standalone comment if the source contains one. The current parser requires the first token to be `flow`; initial newline tokens are not skipped.
- Blank lines are skipped within workflow bodies, including between items and before closing braces. Closing braces do not require a following newline.
- Simple statements require a newline, but blocks may contain zero statements.
- Commas may not be trailing commas in lists, records, argument lists or parameter lists.
- Newlines are supported in list and record literals as specified above, but not freely inside parenthesized expressions, call argument lists or task parameter lists.
- The postfix call grammar is more permissive than supported runtime calls: only named tasks and built-ins are valid executable call targets. `return` is supported inside tasks only; the parser does not yet enforce this constraint.
- Type annotations are optional identifiers, not runtime type constraints.

---

## 16. Error Handling

FlowScript distinguishes between **syntax errors** and **runtime errors**. Syntax errors are detected before execution begins, while runtime errors occur during workflow execution when evaluating expressions or invoking built-in operations.

When an error occurs, the TaskKernel runtime attempts to provide clear diagnostic information to help identify and resolve the issue.

---

### 16.1 Syntax Errors

Syntax errors occur when the source code does not conform to the FlowScript grammar.

Examples include:

- Missing or unmatched braces
- Missing parentheses
- Unexpected tokens
- Invalid statements
- Missing identifiers
- Malformed expressions

#### Example

```flowscript
flow user_import {

    let response =

}
```

Since the variable declaration is incomplete, the parser reports a syntax error and workflow execution does not begin.

---

### 16.2 Runtime Errors

Runtime errors occur after a workflow has been successfully parsed and execution has started.

Examples include:

- Failed HTTP requests
- Database operation failures
- Calling an undefined task
- Accessing an undefined variable
- Invalid operation on a value
- Failure within a built-in function

#### Example

```flowscript
let result = 10 / 0
```

Division by zero raises a runtime error. HTTP transport failures also raise errors, but ordinary non-2xx HTTP responses are returned as records; inspect `response.status` to decide how to handle them.

---

### 16.3 Error Reporting

Whenever possible, FlowScript reports useful diagnostic information for each error.

Diagnostic information may include:

- Error category
- Error message
- Line number
- Column number
- Source location

Providing precise diagnostics helps identify the location and cause of an error within a workflow.

---

### 16.4 Execution Behavior

If a syntax error is encountered, workflow execution is terminated before interpretation begins.

Unhandled runtime errors stop the workflow and are reported by TaskKernel. A step with an `on_fail` block can instead recover from a FlowRuntimeError or request a retry. See Section 12.5 for retry semantics. A successfully completed handler without a retry request marks the step recovered and lets the workflow continue. If the handler fails, retry requests exhaust the permitted budget, or the statement budget is exceeded, the workflow fails. Unexpected internal exceptions are not treated as recoverable step errors. Syntax errors occur before any workflow executes.

---

## 17. Unsupported Features

FlowScript Version 1.0 is intentionally designed as a focused domain-specific language (DSL) for backend workflow automation. To keep the language simple, predictable, and easy to implement, several features commonly found in general-purpose programming languages are intentionally excluded.

The language deliberately remains small; the following features are currently unsupported.

---

### Unsupported Language Features

The following features are **not supported** in FlowScript Version 1.0:

- Classes and object-oriented programming
- Modules and import statements
- General-purpose exception handling (`try`, `catch`, `finally`); step-level `on_fail` is supported
- Lambda or anonymous functions
- User-defined operators
- Operator overloading
- Generics
- Inheritance and polymorphism
- User-defined data types
- Multi-line comments
- Asynchronous language constructs (`async` / `await`)
- Concurrency primitives inside scripts
- First-class functions, method calls and closures
- List indexing, slicing and collection mutation syntax
- Runtime type-annotation enforcement and a null literal
- Native event subscriptions or event-triggered workflow scheduling
- Automatic transaction rollback across workflow steps or retry attempts

---

### Design Philosophy

FlowScript is designed to describe backend workflows rather than serve as a general-purpose programming language.

Version 1.0 focuses on providing a concise and readable syntax for:

- Defining workflows
- Organizing reusable tasks
- Executing backend operations
- Controlling workflow execution
- Integrating with backend services through built-in operations

Features that do not directly support these goals have been intentionally excluded.

---

### Future Evolution

Some unsupported features may be considered for future versions of FlowScript if they improve the language without compromising its simplicity or workflow-oriented design.

The inclusion of a feature in future versions is not guaranteed.

   ---

## 18. Complete Examples

### 18.1 Workflow execution and recovery

This complete example demonstrates tasks, flow-level variables, record access, loops, step-level recovery and output without depending on external services.

```flowscript
flow order_processing {
    task calculate_total(price: Number, quantity: Number) {
        return price * quantity
    }

    let orders = [{"price": 25, "quantity": 2}, {"price": 10, "quantity": 3}]
    let total = 0

    step "Calculate totals" {
        for order in orders {
            total = total + calculate_total(order.price, order.quantity)
        }
        print("Total:", total)
    }

    step "Optional operation" {
        let result = 1 / 0
    } on_fail {
        log("Optional operation failed; continuing")
    }

    step "Complete" {
        print("Workflow completed")
    }
}
```

The first step calculates a total of 80. The second step intentionally raises a runtime error; its handler completes successfully, marking that step recovered. The final step still executes, demonstrating the difference between a recovered error and an unhandled failure.

### 18.2 Self-hosted backend integration

The next example demonstrates HTTP, database operations, Redis Pub/Sub and notifications. It requires a reachable HTTP service, a configured `WORKFLOW_DB_URL` with a `users` table accepting the columns `external_id`, `name` and `email`, configured `REDIS_URL`, and at least one notification webhook. These are example application tables, not the TaskKernel platform's execution-log tables.

```flowscript
flow user_import {
    task fetch_user() {
        return http_get("https://jsonplaceholder.typicode.com/users/1")
    }

    step "Fetch and import user" {
        let response = fetch_user()

        if response.status == 200 {
            let user = response.body
            let inserted = db_insert("users", {
                "external_id": user.id,
                "name": user.name,
                "email": user.email
            })

            publish_event("user.import.completed", {"id": user.id})
            notify("User import completed")
            log(inserted.row_count)
        } else {
            log("User import skipped: unexpected HTTP status")
        }
    }
}
```

The database write, event publication and notification are separate operations, not an atomic transaction. This example does not retry mutations or promise exactly-once insertion. A non-200 response is explicitly logged and skipped; an unhandled runtime error fails the workflow.

The integration example is syntactically valid but successful execution depends on the stated external configuration and service availability.

---

## 19. Conclusion

FlowScript Version 1.0 is a domain-specific scripting language designed for backend workflow automation within the TaskKernel platform. It provides a concise and readable way to define workflows that interact with backend services through a consistent set of language constructs and built-in operations.

This specification defines the syntax, execution model, and language features supported in FlowScript Version 1.0. It serves as the primary reference for the implementation of the FlowScript lexer, recursive descent parser, interpreter, and TaskKernel runtime.

As the implementation evolves, this document will be updated to reflect the capabilities of the language. The specification distinguishes supported language behavior from current implementation limitations and will be kept synchronized with the runtime.
export const examples = [
  {
    key: 'hello', name: 'Hello, FlowScript', eyebrow: 'GETTING STARTED',
    description: 'Run two simple steps and see their structured execution trace.',
    code: `flow hello_world {
    step "Introduction" {
        print("Hello from TaskKernel")
        let project = "FlowScript"
        log("A workflow with a little personality")
    }

    step "A little arithmetic" {
        let count = 5
        print(count * 2)
    }
}\n`,
  },
  {
    key: 'http', name: 'HTTP request', eyebrow: 'LIVE DEMO',
    description: 'Call an explicitly allowlisted public demo API.',
    code: `flow fetch_a_todo {
    step "Request public data" {
        let result = http_get("https://jsonplaceholder.typicode.com/todos/1")
        print(result.status)
        print(result.body)
    }

    step "Finished" {
        log("The API request is complete")
    }
}\n`,
  },
  {
    key: 'logic', name: 'Control flow', eyebrow: 'LANGUAGE',
    description: 'Explore variables, loops and conditions.',
    code: `flow little_decisions {
    step "Count and decide" {
        let numbers = [1, 2, 3, 4]
        for number in numbers {
            if number > 2 {
                print(number)
            }
        }
    }
}\n`,
  },
  {
    key: 'wait', name: 'Wait & log', eyebrow: 'OBSERVABILITY',
    description: 'Watch a step with a brief delay, then inspect its timing.',
    code: `flow observe_time {
    step "Beginning" {
        log("Starting the workflow")
    }

    step "A short pause" {
        wait(1)
        log("One second later")
    }
}\n`,
  },
]

export const defaultExample = examples[0]
export function exampleFor(key) { return examples.find(x => x.key === key) || defaultExample }

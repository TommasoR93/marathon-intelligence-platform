# API

1. when config vs runtime


Configuration = decisions you make about how the client should behave.
Runtime state = information that changes while the client is running.
Request-specific arguments = information that belongs to one particular API call.

1. Configuration

In your constructor:
def __init__(self, api_key, time_interval=0.1):
    self.api_key = api_key
    self.time_interval = time_interval

These are configuration values.

Why?

Because they describe how this particular client should operate.

For example:
client = ESearchClient(
    api_key="abc123",
    time_interval=0.5
)
You're saying:

"Create a PubMed client using this API key and wait at least 0.5 seconds between requests."

Those values generally remain the same throughout the client's lifetime.

self.api_key = api_key

This is configuration because the client needs to know which API credentials to use.

self.time_interval = time_interval

Also configuration because you're telling the client how it should behave with respect to rate limiting.

You could think of configuration as:
"What rules should this object follow?"

2. Runtime state

Now look at:

self.last_request_time = 0

This is different.

You don't pass it when creating the client:
client = ESearchClient(...)

Instead, the object initializes it internally.

Then this value changes as the program runs:

def rate_limit(self):
    now = time.time()
    elapsed = now - self.last_request_time

    if elapsed < self.time_interval:
        time.sleep(self.time_interval - elapsed)

    self.last_request_time = time.time()

Imagine:
Client created
    |
    | last_request_time = 0
    |
    v
First request
    |
    | last_request_time = 10:00:01
    |
    v
Second request
    |
    | last_request_time = 10:00:01.5
    |
    v
Third request
    |
    | last_request_time = 10:00:02

last_request_time is runtime state because it represents something that happened while the object was running.

You don't configure it.

You don't tell the client:

last_request_time=123456789

The client manages it itself.

So:

Configuration is supplied to the object. Runtime state is maintained by the object.

3. Request-specific arguments

Then you have another category:

def make_request(self, endpoint, params):

endpoint
params

are request-specific arguments.

They describe this particular request.

For example:
self.make_request(
    "esearch",
    params={
        "db": "pubmed",
        "term": "cancer",
        "retmax": 20
    }
)

The next request might be:

self.make_request(
    "esearch",
    params={
        "db": "pubmed",
        "term": "diabetes",
        "retmax": 50
    }
)

The client configuration hasn't changed.

But the request information has.

So we can classify your variables like this:

| Variable            | Category               | Why?                                         |
| ------------------- | ---------------------- | -------------------------------------------- |
| `api_key`           | Configuration          | How the client authenticates                 |
| `time_interval`     | Configuration          | How the client rate-limits                   |
| `last_request_time` | Runtime state          | Tracks what happened during execution        |
| `session`           | Runtime/internal state | Holds the HTTP session used during execution |
| `endpoint`          | Request-specific       | Which API endpoint to call                   |
| `params`            | Request-specific       | Parameters for this particular request       |
| `query`             | Request-specific       | Search term for one search                   |
| `retmax`            | Request-specific       | Number of results for one search             |
| `pmids`             | Request-specific       | IDs for one fetch                            |

4. Why put configuration in __init__?

This is one of the most important concepts.

Suppose you did:

class PubMedClient:

    def __init__(self, api_key, time_interval=0.1):
        self.api_key = api_key
        self.time_interval = time_interval

Then you can create two clients with different configurations:

client1 = ESearchClient(
    api_key="KEY1",
    time_interval=0.1
)

client2 = ESearchClient(
    api_key="KEY2",
    time_interval=1.0
)

They are instances of the same class, but they have different configuration.

Conceptually:

ESearchClient #1
├── api_key = KEY1
├── time_interval = 0.1
├── last_request_time = ...
└── session = ...

ESearchClient #2
├── api_key = KEY2
├── time_interval = 1.0
├── last_request_time = ...
└── session = ...

This is one of the main purposes of __init__:

Take information needed to configure an object and turn it into instance attributes.

5. Why isn't last_request_time an argument?

You could technically do this:

def __init__(self, api_key, time_interval=0.1, last_request_time=0):

But that would be a bad design.

Why?

Because the caller shouldn't need to know or care about the client's internal history.

Imagine having to do:

client = ESearchClient(
    api_key="abc",
    time_interval=0.1,
    last_request_time=0
)

And then after a request:

client = ESearchClient(
    api_key="abc",
    time_interval=0.1,
    last_request_time=1723551234
)

That's nonsense from the user's perspective.

The client should manage this itself.

That's why:

self.last_request_time = 0

is internal state.

6. A useful mental model

Think of your object as a machine.

You configure the machine when you create it:

              CONFIGURATION
                    ↓
        ┌─────────────────────┐
        │     PubMedClient    │
        │                     │
        │ api_key             │
        │ time_interval       │
        └──────────┬──────────┘
                   │
                   ↓
              RUNNING
                   │
          ┌────────┴────────┐
          ↓                 ↓
   runtime state      requests
          │                 │
          ↓                 ↓
 last_request_time    endpoint
 session              params

 So there are three questions you can ask about a variable:

Question 1

"Does the user need to decide this when creating the object?"

If yes → probably configuration.

api_key
time_interval

Question 2

"Does this value change as the object performs its work?"

If yes → probably runtime state.

Question 2

"Does this value change as the object performs its work?"

If yes → probably runtime state.

Question 3

"Does this value describe one particular operation?"

If yes → probably request-specific information

query
retmax
pmids
endpoint
params

In general:
Configuration

How should this object behave for its lifetime

api_key
time_interval
max_retries

Runtime state

What has happened to this object while it has been running?

last_request_time
session

Request-specific data

What does this particular operation need?

query
pmids
retmax
endpoint
params

And that's why your design is quite sensible:

client = ESearchClient(
    api_key="...",
    time_interval=0.1
)

You configure the client once.

Then:

client.esearch("cancer")
client.esearch("diabetes")
client.esearch("alzheimer")

Each call supplies request-specific information, while the client internally maintains its runtime state and consistently applies its configuration.

That's essentially the object-oriented idea here: configuration defines the object's behavior, state records its history, and method arguments describe the current operation.



2. when to use super

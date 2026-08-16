from __future__ import annotations #this makes Python treat type annotations  more flexible (mostrly a typing convenience)

import logging
import threading
import time #to use monotonic instead of time.time because it is designed for measuring elapsed time

from dataclasses import  dataclass #this is used for configuration. Instead of manually writing 
# class PubMedConfig(
#     def __init__(
#         self,
#         api_key = None,
#         base_url = ...,
#         ..
#     ):
#     ...
)
# You can write:
# @dataclass(frozen=True)
# class PudmMedConfif:
#     api_key: str | None = None
#     base_ur: str = ...
#It is mainly meant to store data and it is convenient because 
# when the class primarly nrepresents data/state because Python generates common bolerplate for you
#frozen=True means the configuration is immmutable after creation

from typing import Mapping, Protocol, Sequence

# A Protocol defines what an object must be able to do, without defining what the object actually is.
1. Imagine you need something that can send()

Suppose you write:
1. Imagine you need something that can send()

Suppose you write:
Your application needs an object that has:
send(message)
You could define:
class Sender(Protocol):
    def send(self, message):
        ...
You're saying:

"I don't care what kind of object you give me. I just require that it has a send() method."
2. Why is that useful?

Imagine you have two completely different implementations:
class EmailSender:
    def send(self, message):
        print("Sending email")


class SmsSender:
    def send(self, message):
        print("Sending SMS")
They are completely unrelated classes.

But both can satisfy:
send(message)
So your application can work with either one.
def notify(sender: Sender):
    sender.send("Hello")

Then:
notify(EmailSender())
or:
notify(SmsSender())
The function doesn't care whether it's an email sender or SMS sender.
In your code:
class RequestsTransport:
    ...
    
    def get(
        self,
        endpoint: str,
        params: Mapping[str, str | int],
    ) -> Response:
        ...
        Notice something important.

You didn't write:
class RequestsTransport(Transport):
    RequestsTransport simply happens to satisfy the Transport interface.
Conceptually:
                 Transport
                 Protocol
                    │
          "must have get()"
                    │
             ┌──────┴──────┐
             │             │
             ▼             ▼
   RequestsTransport   FakeTransport
             │             │
          get()          get()
The biggest benefit is Testing.

#Sequence after you see that the method accepts a Sequence of PMIDS

import requests
from requests import Response
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# low level vs high level
1. High-level vs low-level

Imagine you want to search PubMed.

At the high level, you think:

"Search PubMed for cancer."

You don't think:

"Create an HTTP connection, build a URL, configure retries, set a timeout, acquire a lock, send a GET request..."

Those are low-level details.

So:

High-level

Deals with what you want to accomplish.

"Search PubMed"
"Fetch these articles"
Low-level

Deals with how the computer actually accomplishes it.

HTTP GET
URL
TCP connection
timeout
retry
session
locks
rate limiting
2. Apply that directly to your code

You have:

class ESearchClient:

This is relatively high-level.

Why?

Because it exposes:

def esearch(
    self,
    query: str,
    retmax: int = 20,
)

The caller can say:

client.esearch("cancer")

That's a meaningful operation:

"Search PubMed."

The caller doesn't need to know anything about HTTP.

Now look at:

class RequestsTransport:

This is low-level.

It deals with:

self._session.get(...)
Retry(...)
HTTPAdapter(...)
timeout=(...)
threading.Lock()
time.monotonic()

These are implementation details of how communication happens.

So:

HIGH LEVEL
    │
    │  "Search PubMed"
    ▼
ESearchClient




LOW LEVEL
    │
    │  "Perform HTTP GET with retry,
    │   timeout, rate limiting..."
    ▼
RequestsTransport
3. Why do we care about separating them?

Because you don't want your ESearchClient to look like this:

class ESearchClient:


    def esearch(self, query):
        # validate query


        # build PubMed parameters


        # construct URL


        # add API key


        # configure HTTP session


        # rate limit


        # acquire lock


        # retry request


        # catch requests.Timeout


        # catch requests.RequestException


        # convert HTTP errors


        # return response

That's one class doing everything.

Then EFetchClient would need to repeat most of it.

Instead:

ESearchClient
    │
    │ "I need an HTTP request"
    ▼
something else handles HTTP

That "something else" is your transport.

4. Now we can understand Transport

You created:

class Transport(Protocol):
    def get(
        self,
        endpoint: str,
        params: Mapping[str, str | int],
    ) -> Response:
        ...

This means:

"I need something that can perform a GET request."

You don't say how.

Then you have:

class RequestsTransport:

which says:

"I'll implement that using the requests library."

So:

                 Transport
                    │
                    │ "must provide get()"
                    ▼
            RequestsTransport
                    │
                    │ uses
                    ▼
              requests.Session

Transport is an abstraction.

RequestsTransport is the concrete implementation.

5. Now where does PubMedService fit?

This is where it gets interesting.

You have:

class PubMedService:

It's not as low-level as RequestsTransport.

But it's also not as high-level as ESearchClient.

It's in the middle.

Why?

Because it knows something about PubMed, but it doesn't know about individual operations like ESearch and EFetch.

For example:

def _with_common_params(self, params):
    result = dict(params)


    if self._config.api_key:
        result["api_key"] = self._config.api_key


    return result

That's PubMed-specific.

You're saying:

"Whenever we make a PubMed request, we may need to add the PubMed API key."

That's not the job of generic HTTP transport.

But it's also common to both ESearch and EFetch.

So:

HIGH
─────────────────────────────
ESearchClient
EFetchClient
─────────────────────────────
        PubMedService
─────────────────────────────
RequestsTransport
─────────────────────────────
requests.Session
LOW
6. Why is PubMedService shared?

Because both ESearchClient and EFetchClient need the same PubMed-specific functionality.

Look at ESearch:

return self._service.request(
    "esearch",
    params,
)

EFetch:

return self._service.request(
    "efetch",
    params,
)

They're doing almost the same thing.

The difference is the endpoint and parameters.

ESearch:
    endpoint = "esearch"
    parameters = search parameters


EFetch:
    endpoint = "efetch"
    parameters = PMID parameters

But both need:

    add API key
    send PubMed request

So you put that common part in:

PubMedService
7. Think of PubMedService as a middleman

Suppose:

ESearchClient

wants to search.

It says to the service:

"Hey, make an ESearch request with these parameters."

The service says:

"Okay. I'll add the common PubMed stuff."

Then it says to the transport:

"Please make this HTTP GET."

The transport says:

"Okay, I'll handle sessions, retries, timeout, rate limiting, etc."

So:

ESearchClient
     │
     │ "search"
     ▼
PubMedService
     │
     │ "PubMed request + API key"
     ▼
RequestsTransport
     │
     │ "HTTP GET"
     ▼
PubMed
8. Now your constructor makes sense

You have:

class PubMedService:


    def __init__(
        self,
        transport: Transport,
        config: PubMedConfig,
    ) -> None:
        self._transport = transport
        self._config = config

Read this in plain English:

"To create a PubMedService, give me something capable of doing HTTP and give me the PubMed configuration."

So:

service = PubMedService(
    transport=actual_transport,
    config=config,
)

means:

PubMedService
     │
     ├── has a Transport
     │
     └── has PubMedConfig

That's composition.

9. Then your clients receive the service

You have:

class ESearchClient:


    def __init__(
        self,
        service: PubMedService,
    ) -> None:
        self._service = service

Plain English:

"ESearchClient needs a PubMedService to do its work."

And:

class EFetchClient:


    def __init__(
        self,
        service: PubMedService,
    ) -> None:
        self._service = service

Plain English:

"EFetchClient also needs a PubMedService."

That's why the service is shared.

10. Your factory creates the chain

This:

actual_transport = transport or RequestsTransport(config)

creates the low-level piece.

Then:

service = PubMedService(
    transport=actual_transport,
    config=config,
)

creates the middle piece.

Then:

ESearchClient(service)

and:

EFetchClient(service)

create the high-level pieces.

So your factory builds:

                  PubMedClients
                       │
             ┌─────────┴─────────┐
             ▼                   ▼
       ESearchClient        EFetchClient
             │                   │
             └─────────┬─────────┘
                       ▼
                 PubMedService
                       │
                       ▼
                RequestsTransport
                       │
                       ▼
                 requests.Session
                       │
                       ▼
                   PubMed API
11. One important correction to your comments

You currently wrote:

class PubMedService:
    """
    Low-level PubMed service.
    """

I would not call it low-level.

I'd call it something like:

class PubMedService:
    """
    Shared PubMed request service.


    Adds common PubMed parameters and delegates HTTP
    execution to the transport.
    """

Because your actual low-level component is:

RequestsTransport
12. The easiest rule to remember

When you're looking at a class, ask:

"Does this class describe WHAT I want?"

Then it's probably higher-level.

esearch("cancer")
efetch(["12345"])
"Does this class describe HOW the computer communicates?"

Then it's probably lower-level.

session.get(...)
timeout=...
retry=...
HTTPAdapter(...)
"Does this class contain rules common to this particular API?"

Then it's probably a middle/service layer.

add api_key
PubMed endpoint handling
common PubMed request behavior

So your architecture is:

WHAT
 ↓
ESearchClient / EFetchClient
 ↓
PUBMED-SPECIFIC HOW
 ↓
PubMedService
 ↓
HTTP HOW
 ↓
RequestsTransport
 ↓
requests

That's the entire reason for the separation. You are separating what the application wants from PubMed rules from how HTTP is physically performed.

Best practice:
Yes — separating high-level and low-level responsibilities is a widely used software-design best practice, but it's not a rule that every project must follow.

The important principle is:

High-level code should focus on business/application behavior; low-level code should handle technical implementation details.

This is closely related to the Dependency Inversion Principle (DIP) and Separation of Concerns.

In your PubMed example

You have roughly:

HIGH LEVEL
────────────────────
ESearchClient
EFetchClient


"What does the application want?"
────────────────────
PubMedService


"What does PubMed require?"
────────────────────
RequestsTransport


"How do I perform HTTP?"
────────────────────
LOW LEVEL

That's a sensible separation.

For example, this is high-level:

client.esearch("cancer")

The caller cares about:

Search PubMed.

It shouldn't have to care about:

requests.Session()
HTTPAdapter()
Retry()
timeout
threading.Lock()
time.monotonic()

Those are low-level implementation details.

But don't overdo it

This is important.

"Best practice" does not mean "always create a high-level class, a service class, a transport class, a repository class, a factory, etc."

You could easily create an unnecessarily complicated architecture:

ApplicationService
    ↓
DomainService
    ↓
PubMedService
    ↓
RequestService
    ↓
HTTPService
    ↓
TransportService
    ↓
HTTPAdapter
    ↓
requests

That's probably worse.

A good rule is:

Create a layer when there is a meaningful responsibility boundary.

In your case, there actually is one:

ESearchClient
    → PubMed-specific operation


PubMedService
    → common PubMed behavior


RequestsTransport
    → generic HTTP behavior

Those boundaries make sense because the responsibilities are genuinely different.

And there's another benefit

Your high-level code can then be tested without making real HTTP requests.

For example:

fake_transport = FakeTransport(...)
service = PubMedService(fake_transport, config)
client = ESearchClient(service)

You can test:

client.esearch("cancer")

without involving:

the internet
requests
retries
real PubMed
rate limiting

That's one of the strongest practical reasons to separate the layers.

So, yes: the separation you're learning is a best-practice pattern. Just remember that the goal isn't to have "many layers"; the goal is to keep different responsibilities from becoming tangled together.
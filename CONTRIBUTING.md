## Contributing to Pycord

First off, thanks for taking the time to contribute. It makes the library substantially better. :+1:

The following is a set of guidelines for contributing to the repository. These are guidelines, not
hard rules.

## This is too much to read! I want to ask a question!

Generally speaking questions are better suited in our resources below.

- The official support server: https://pycord.dev/discord
- [The FAQ in the documentation](https://docs.pycord.dev/en/master/faq.html)
- [StackOverflow's `pycord` tag](https://stackoverflow.com/questions/tagged/pycord)

Please try your best not to ask questions in our issue tracker. Most of them don't belong there
unless they provide value to a larger audience.

## Good Bug Reports

Please be aware of the following things when filing bug reports.

1. Don't open duplicate issues. Please search your issue to see if it has been asked already.
   Duplicate issues will be closed.
2. When filing a bug about exceptions or tracebacks, please include the _complete_ traceback.
   Without the complete traceback the issue might be **unsolvable** and you will be asked to provide
   more information.
3. Make sure to provide enough information to make the issue workable. The issue template will
   generally walk you through the process but they are enumerated here as well:
   - A **summary** of your bug report. This is generally a quick sentence or two to describe the
     issue in human terms.
   - Guidance on **how to reproduce the issue**. Ideally, this should have a small code sample that
     allows us to run and see the issue for ourselves to debug. **Please make sure that the token is
     not displayed**. If you cannot provide a code snippet, then let us know what the steps were,
     how often it happens, etc.
   - Tell us **what you expected to happen**. That way we can meet that expectation.
   - Tell us **what actually happens**. What ends up happening in reality? It's not helpful to say
     "it fails" or "it doesn't work". Say _how_ it failed, do you get an exception? Does it hang?
     How are the expectations different from reality?
   - Tell us **information about your environment**. What version of Pycord are you using? How was
     it installed? What operating system are you running on? These are valuable questions and
     information that we use.

If the bug report is missing this information then it'll take us longer to fix the issue. We will
probably ask for clarification, and barring that if no response was given then the issue will be
closed.

## Setting Up a Development Environment

Pycord uses [uv](https://docs.astral.sh/uv/) to manage its development environment. Once
[uv is installed](https://docs.astral.sh/uv/getting-started/installation/), you can setup your dev
environment with:

```sh
uv sync --extra voice
```

Here are some additional useful commands:

- Run the tests: `uv run pytest`, or `uv run tox` to test against every supported Python version.
- Run the linter: `uv run pylint discord/`
- Run the formatters:
  - `uv run black <files>` to format python source files
  - `uv run mdformat <files>` to format markdown files
- Build the documentation (requires Python 3.13 or newer): `uv sync --extra voice --group docs`,
  then `uv run sphinx-build -b html docs docs/_build/html`.

## Submitting a Pull Request

Submitting a pull request is fairly simple, just make sure it focuses on a single aspect and doesn't
manage to have scope creep and it's probably good to go. It would be incredibly lovely if the style
is consistent to that found in the project. This project follows PEP-8 guidelines (mostly) with a
column limit of 120.

In addition, it is required that you use our pull request template. 
Removing the template will result in your pull request being closed and locked.

## Use of "type: ignore" comments

In some cases, it might be necessary to ignore type checker warnings for one reason or another. If
that is the case, it is **required** that a comment is left explaining why you are deciding to
ignore type checking warnings.

## Licensing

By submitting a pull request, you agree to and accept the following:

1. You hold the copyright on all submitted code inside said pull request.
2. You transfer all rights to the owner of this repository.
3. If you are found to be in fault with any of the above, we shall not be held responsible in any
   way after the pull request has been merged.

## Git Commit Styling

As we squash all pull requests, there is no hard requirement to follow a commit convention.

We do, however, require all pull request titles to follow the 
[conventional commits](https://www.conventionalcommits.org/en/v1.0.0/) style. 
Optionally, the [gitmoji](https://gitmoji.dev) style guide would make your pull look more 
lively and different to others.

## AI Usage Policy

Every contribution or communication must have a responsible human who is accountable for that 
contribution and reviews it for submission, and must transparently disclose any non-trivial use
of automations, including but not limited to LLM‐based AI tools.

The use of LLMs or AI tools by new contributors is highly discouraged, and will likely result in the
direct closure of your issue or pull request.

More details are visible below.

### Disclosure

The use of LLMs or other AI tools must be disclosed at all times. Disclosure is required for **any** interaction or contribution including, but not limited to, the following:

- Modifying code
- Modifying documentation
- Discussion with maintainers
- Issue bodies and comments
- Pull request bodies and comments

The disclosure must specify the tools used and the scope of their application. The primary location
of disclosure should be in the body of issues and pull requests.

### Accountability

If you submit a contribution, you are responsible for it, regardless on the use of any automated 
tooling. Before submission, it is required that you understand what your contribution does, and
that it is correct. You are also responsible for ensuring

When using output from automated tools in contributions, you **must** establish confidence in 
that output. This should be done through manual review of the output, or additional automation
(such as unit tests). "Vibe coding" without review is not permitted. When using automation to 
verify output, the verification tooling used is also subject to our AI Usage policy, including
disclosure.

Furthermore, as outlined earlier in §"Licensing," by submitting a pull request, you agree that you
hold the copyright on your contribution, and that you understand how your submitted code works and
are able to explain its purpose, behavior, and impact when requested.

### Use of LLM Output in Prose

Prose in comments, issues, pull request descriptions, reviews, and commit message bodies must
not contain LLM output. Manually selected quotes of relevant code, discussion, or documentation are 
exempt from this.

If you are not a native English speaker, using LLMs or other AI tools for translation is
discouraged. It can distort your intended meaning and make a human-written contribution look
AI-generated. Please use a non-LLM-based translation tool such as [DeepL](https://deepl.com)
instead.

AI agents are explicitly prohibited from automatically making comments, opening 
pull requests, issues, or otherwise communicating in our repository with no exceptions.

### Exemptions

The following are fully or partially exempt from our AI policy:

* Use of standard deterministic editor/IDE/formatter/text transformation tooling to produce 
  changes that the author manually reviews and understands is exempt, 
  including inline "auto‐completion" (even if LLM‐based) of short, rote snippets of 
  text that do not contribute anything beyond boilerplate the author would have written anyway.

* Use of standard community automation is exempt, such as `renovate`, or other 
  maintainer‐approved bots that run update scripts.

* Use of AI tools for research, testing, debugging, or private review (for feedback on code 
  or prose writing) is out of scope, if no substantial amount of their output is included in 
  the resulting contribution.
  However, if these tools had a significant technical influence on your contribution, you are 
  still responsible for it per the Accountability section, and are expected to disclose this 
  where relevant.

* Use of machine translation is exempt from the requirement to understand the translated output,
  and from the ban in the ["Use of LLM output in prose" section above](#use-of-llm-output-in-prose).
  However, the requirements of appropriate confidence in the original text, responsibility, 
  and disclosure still apply, and you are encouraged to additionally include the original 
  untranslated contribution.

* Use of automation in a contribution clearly marked as not being ready for merge 
  (e.g. a draft pull request) is exempt from the requirement for full self‐review, as long as 
  some amount of review has been done and it is expected that the requirements will be met by 
  the time it is marked as ready.
  This does not waive any other requirement.

* Use of automated tools to develop upstream dependencies is not in scope.

* Any form of automation (including LLMs) may be used to generate the subject (first line) 
  or trailers (e.g. `Changelog: ...`, `Assisted-by: ...`) of a commit message.
  Disclosure of this is not required.


### Enforcement

If you believe that someone is using automation without appropriate disclosure and review, 
you can politely ask them if that’s the case and point them to this policy as appropriate. 
Please assume good faith and remain civil; it’s not always possible to determine, 
and it is more likely that someone overlooked this policy than deliberately violated it.

If a contribution is clearly in violation of the policy, it can be closed or hidden, 
preferably after informing the contributor of the policy. Repeated violations are grounds 
for further moderation action, such as a temporary or permanent ban from our organization.
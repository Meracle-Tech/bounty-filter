"""Read-only triage for advertised GitHub issue rewards. Python 3.10+."""
import argparse
from datetime import date, timedelta
import json
import os
import re
import sys
from urllib import error, parse, request

NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?"
MONEY = re.compile(
    rf"(?<!\w)(?:(?:US\$|\$|USDC?\s+)\s*({NUMBER})|({NUMBER})\s*USDC?\b)(?!\d)", re.I
)
REWARD = re.compile(r"\bbount(?:y|ies)\b|\breward\b|\bpayout\b", re.I)
EXCLUDE = re.compile(
    r"\b(?:bounty proposal|proposed bounty|requesting|seeking funding|pending funding|"
    r"already paid|already claimed|reward paid|bounty paid|bounty closed|no bounty|"
    r"contest|prize pool|first to (?:merge|submit)|winner takes all|"
    r"entry fee|participation fee|registration fee|deposit required|pay to enter|"
    r"no ai|ai.{0,20}(?:prohibited|not allowed|forbidden)|human.only)\b", re.I
)
AI_OK = re.compile(r"\bai(?:[- ]assisted(?: (?:code|work|contributions))?| tools| agents)?"
                   r"(?: is| are)? (?:allowed|welcome|permitted|encouraged)\b", re.I)


def screen(item, minimum=40, maximum=80):
    """Return one review candidate or None. Never infer payment from a label alone."""
    if (item.get('state') != 'open' or item.get('pull_request') is not None
            or item.get('assignees') or item.get('assignee') or item.get('locked')):
        return None
    url = item.get('html_url', '')
    if not re.fullmatch(r'https://github\.com/[\w.-]+/[\w.-]+/issues/\d+', url):
        return None
    title = ' '.join(item['title'].split())
    # Reposts often advertise another repository's issue, already claimed elsewhere.
    if re.search(r'\b(proposal|bounty claim|request for funding)\b', title, re.I):
        return None
    if re.search(r'[\w.-]+/[\w.-]+#\d+', title):
        return None
    body = item.get('body') or ''
    labels = [label['name'] for label in item.get('labels', [])]
    combined = '\n'.join([title, *labels, body])
    if EXCLUDE.search(combined):
        return None
    amounts = []
    for line in combined.splitlines():
        if REWARD.search(line):
            for match in MONEY.finditer(line):
                amounts.append(float((match[1] or match[2]).replace(',', '')))
    if len(set(amounts)) != 1 or not minimum <= amounts[0] <= maximum:
        return None
    owner = item.get('author_association') in {'OWNER', 'MEMBER', 'COLLABORATOR'}
    return dict(title=title, url=url, amount=amounts[0], comments=item.get('comments', 0),
                project_author=owner, ai_signal=bool(AI_OK.search(combined)))


def shortlist(items, minimum, maximum):
    unique = {}
    for item in items:
        row = screen(item, minimum, maximum)
        if row:
            unique[row['url']] = row
    return sorted(unique.values(), key=lambda r: (
        not r['project_author'], not r['ai_signal'], r['comments'], -r['amount']))


def fetch(days):
    since = date.today() - timedelta(days=days)
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'meracle-bounty-filter'}
    if os.getenv('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    for keyword in ('bounty', 'reward'):
        query = f'is:issue is:open is:public no:assignee created:>={since} {keyword} in:title,body'
        params = parse.urlencode(dict(q=query, sort='created', order='desc', per_page=100))
        req = request.Request('https://api.github.com/search/issues?' + params, headers=headers)
        with request.urlopen(req, timeout=20) as response:
            data = json.load(response)
        if data.get('incomplete_results'):
            print('GitHub returned partial results.', file=sys.stderr)
        yield from data['items']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--days', type=int, default=7)
    parser.add_argument('--min', type=float, default=40)
    parser.add_argument('--max', type=float, default=80)
    parser.add_argument('--file', help='Read an offline GitHub search response')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    if not 1 <= args.days <= 365 or not 0 <= args.min <= args.max:
        parser.error('Use 1–365 days and an ordered nonnegative reward range.')
    try:
        if args.file:
            with open(args.file, encoding='utf-8') as stream:
                items = json.load(stream)['items']
        else:
            items = fetch(args.days)
        results = shortlist(items, args.min, args.max)
    except error.HTTPError as exc:
        parser.exit(1, f'GitHub HTTP {exc.code}. Check rate limits or token permissions.\n')
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        parser.exit(1, f'Could not read search data: {exc}\n')
    if args.json:
        print(json.dumps(results, indent=2))
        return
    print(f"{len(results)} lead{'' if len(results) == 1 else 's'}. Verify funding, fees, AI rules and assignment before starting.")
    for r in results:
        author = 'project-affiliated' if r['project_author'] else 'check sponsor'
        ai = 'AI wording found' if r['ai_signal'] else 'check AI rules'
        safe_title = ''.join(c for c in r['title'] if c.isprintable())
        print(f"${r['amount']:g} | {author} | {ai} | {r['comments']} comments")
        print(f"  {safe_title}\n  {r['url']}")


if __name__ == '__main__':
    main()

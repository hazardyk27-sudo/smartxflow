"""Production-only presentation layer. No auth/session/API changes."""
from flask import request
from scripts.website_shell import apply_shell
from scripts.website_public_data import install as install_public_data

PUBLIC=frozenset(('/', '/nedir', '/pricing', '/analysis', '/rehber',
    '/rehber/oran-analizi','/rehber/para-hareketi','/rehber/canli-oran-takibi',
    '/terms','/privacy','/cookies','/disclaimer'))
AUTH=frozenset(('/login','/signup','/forgot-password','/reset-password',
    '/verify-email','/membership-required','/migrate-account'))
VERSION='20261226-website-1'

def install(app):
    install_public_data(app)
    @app.after_request
    def website_design(response):
        if request.path not in PUBLIC | AUTH or request.method not in ('GET','HEAD') or response.status_code!=200 or response.mimetype!='text/html':
            return response
        try:
            raw=response.get_data(as_text=True)
            html=apply_shell(raw,request.path)
            if '</head>' not in html: return response
            import re
            kind='auth' if request.path in AUTH else 'public'
            html=re.sub(r'<body\b([^>]*)>',lambda m:'<body'+m[1]+' data-sxf-redesign="'+kind+'">',html,count=1)
            assets=f'<link rel="stylesheet" href="/static/css/redesign-website.css?v={VERSION}"><link rel="stylesheet" href="/static/css/redesign-mobile-web.css?v={VERSION}" media="(max-width: 700px)"><script defer src="/static/js/redesign-website.js?v={VERSION}"></script>'
            response.set_data(html.replace('</head>',assets+'</head>',1))
        except Exception:
            app.logger.exception('Website design failed; original response preserved')
        return response

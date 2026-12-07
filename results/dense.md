
=== HIT_RATE @ 5 ===
Overall (37 queries): 0.973
  - direct   (14 queries): 1.000
  - symbol   (14 queries): 0.929
  - multi    ( 9 queries): 1.000

Non-perfect cases (1):
  [s03] (symbol) hit_rate=0.00 | HTTP status code 422
      expected: ['tutorial/handling-errors.md', 'tutorial/query-params.md', 'advanced/additional-responses.md']
      got:      ['tutorial/response-status-code.md', 'tutorial/path-operation-configuration.md', 'reference/status.md']

=== RECALL @ 5 ===
Overall (37 queries): 0.892
  - direct   (14 queries): 1.000
  - symbol   (14 queries): 0.929
  - multi    ( 9 queries): 0.667

Non-perfect cases (7):
  [s03] (symbol) recall=0.00 | HTTP status code 422
      expected: ['tutorial/handling-errors.md', 'tutorial/query-params.md', 'advanced/additional-responses.md']
      got:      ['tutorial/response-status-code.md', 'tutorial/path-operation-configuration.md', 'reference/status.md']
  [m01] (multi) recall=0.50 | How do I use a dependency to get the current user from an OAuth2 bearer token?
      expected: ['tutorial/dependencies/index.md', 'tutorial/security/get-current-user.md']
      got:      ['tutorial/security/get-current-user.md', 'tutorial/security/simple-oauth2.md', 'advanced/security/oauth2-scopes.md', 'tutorial/security/oauth2-jwt.md']
  [m02] (multi) recall=0.50 | How do I override a database dependency with a test database in tests?
      expected: ['advanced/testing-dependencies.md', 'how-to/testing-database.md']
      got:      ['advanced/testing-dependencies.md', 'advanced/settings.md', 'tutorial/dependencies/sub-dependencies.md']
  [m03] (multi) recall=0.50 | How do I raise an HTTPException inside a dependency that uses yield?
      expected: ['tutorial/dependencies/dependencies-with-yield.md', 'tutorial/handling-errors.md']
      got:      ['tutorial/dependencies/dependencies-with-yield.md', 'advanced/advanced-dependencies.md']
  [m04] (multi) recall=0.50 | How do I accept form fields and an uploaded file in the same request?
      expected: ['tutorial/request-forms-and-files.md', 'tutorial/request-files.md']
      got:      ['tutorial/request-forms-and-files.md', 'tutorial/request-form-models.md', 'tutorial/request-forms.md']
  [m07] (multi) recall=0.50 | How do I set a custom status code and add a response header in a path operation?
      expected: ['advanced/response-change-status-code.md', 'advanced/response-headers.md']
      got:      ['tutorial/path-operation-configuration.md', 'advanced/response-change-status-code.md', 'tutorial/response-status-code.md', 'advanced/additional-status-codes.md']
  [m09] (multi) recall=0.50 | How do I add a dependency to a whole router or to every path operation in the app?
      expected: ['tutorial/dependencies/global-dependencies.md', 'tutorial/bigger-applications.md']
      got:      ['tutorial/bigger-applications.md', 'tutorial/frontend.md']

=== MRR @ 5 ===
Overall (37 queries): 0.869
  - direct   (14 queries): 0.810
  - symbol   (14 queries): 0.881
  - multi    ( 9 queries): 0.944

Non-perfect cases (8):
  [d02] (direct) mrr=0.50 | How do I declare optional query parameters with default values?
      expected: ['tutorial/query-params.md']
      got:      ['tutorial/query-params-str-validations.md', 'tutorial/query-params.md']
  [d03] (direct) mrr=0.50 | How do I send a JSON request body using a Pydantic model?
      expected: ['tutorial/body.md']
      got:      ['advanced/json-base64-bytes.md', 'tutorial/body.md', 'tutorial/body-nested-models.md', 'tutorial/body-multiple-params.md', 'alternatives.md']
  [d04] (direct) mrr=0.50 | How do I handle file uploads?
      expected: ['tutorial/request-files.md']
      got:      ['reference/uploadfile.md', 'tutorial/request-files.md']
  [d06] (direct) mrr=0.50 | How do I run a task after returning a response?
      expected: ['tutorial/background-tasks.md']
      got:      ['tutorial/middleware.md', 'tutorial/background-tasks.md', 'reference/background.md', 'advanced/response-change-status-code.md']
  [d09] (direct) mrr=0.33 | How do I serve static files like CSS and images?
      expected: ['tutorial/static-files.md']
      got:      ['reference/staticfiles.md', 'advanced/templates.md', 'tutorial/static-files.md', 'how-to/custom-docs-ui-assets.md']
  [s03] (symbol) mrr=0.00 | HTTP status code 422
      expected: ['tutorial/handling-errors.md', 'tutorial/query-params.md', 'advanced/additional-responses.md']
      got:      ['tutorial/response-status-code.md', 'tutorial/path-operation-configuration.md', 'reference/status.md']
  [s13] (symbol) mrr=0.33 | uvicorn --forwarded-allow-ips
      expected: ['advanced/behind-a-proxy.md', 'deployment/https.md']
      got:      ['alternatives.md', 'tutorial/debugging.md', 'advanced/behind-a-proxy.md', 'advanced/websockets.md']
  [m07] (multi) mrr=0.50 | How do I set a custom status code and add a response header in a path operation?
      expected: ['advanced/response-change-status-code.md', 'advanced/response-headers.md']
      got:      ['tutorial/path-operation-configuration.md', 'advanced/response-change-status-code.md', 'tutorial/response-status-code.md', 'advanced/additional-status-codes.md']

=== NDCG @ 5 ===
Overall (37 queries): 0.835
  - direct   (14 queries): 0.859
  - symbol   (14 queries): 0.893
  - multi    ( 9 queries): 0.708

Non-perfect cases (14):
  [d02] (direct) ndcg=0.63 | How do I declare optional query parameters with default values?
      expected: ['tutorial/query-params.md']
      got:      ['tutorial/query-params-str-validations.md', 'tutorial/query-params.md']
  [d03] (direct) ndcg=0.63 | How do I send a JSON request body using a Pydantic model?
      expected: ['tutorial/body.md']
      got:      ['advanced/json-base64-bytes.md', 'tutorial/body.md', 'tutorial/body-nested-models.md', 'tutorial/body-multiple-params.md', 'alternatives.md']
  [d04] (direct) ndcg=0.63 | How do I handle file uploads?
      expected: ['tutorial/request-files.md']
      got:      ['reference/uploadfile.md', 'tutorial/request-files.md']
  [d06] (direct) ndcg=0.63 | How do I run a task after returning a response?
      expected: ['tutorial/background-tasks.md']
      got:      ['tutorial/middleware.md', 'tutorial/background-tasks.md', 'reference/background.md', 'advanced/response-change-status-code.md']
  [d09] (direct) ndcg=0.50 | How do I serve static files like CSS and images?
      expected: ['tutorial/static-files.md']
      got:      ['reference/staticfiles.md', 'advanced/templates.md', 'tutorial/static-files.md', 'how-to/custom-docs-ui-assets.md']
  [s03] (symbol) ndcg=0.00 | HTTP status code 422
      expected: ['tutorial/handling-errors.md', 'tutorial/query-params.md', 'advanced/additional-responses.md']
      got:      ['tutorial/response-status-code.md', 'tutorial/path-operation-configuration.md', 'reference/status.md']
  [s13] (symbol) ndcg=0.50 | uvicorn --forwarded-allow-ips
      expected: ['advanced/behind-a-proxy.md', 'deployment/https.md']
      got:      ['alternatives.md', 'tutorial/debugging.md', 'advanced/behind-a-proxy.md', 'advanced/websockets.md']
  [m01] (multi) ndcg=0.61 | How do I use a dependency to get the current user from an OAuth2 bearer token?
      expected: ['tutorial/dependencies/index.md', 'tutorial/security/get-current-user.md']
      got:      ['tutorial/security/get-current-user.md', 'tutorial/security/simple-oauth2.md', 'advanced/security/oauth2-scopes.md', 'tutorial/security/oauth2-jwt.md']
  [m02] (multi) ndcg=0.61 | How do I override a database dependency with a test database in tests?
      expected: ['advanced/testing-dependencies.md', 'how-to/testing-database.md']
      got:      ['advanced/testing-dependencies.md', 'advanced/settings.md', 'tutorial/dependencies/sub-dependencies.md']
  [m03] (multi) ndcg=0.61 | How do I raise an HTTPException inside a dependency that uses yield?
      expected: ['tutorial/dependencies/dependencies-with-yield.md', 'tutorial/handling-errors.md']
      got:      ['tutorial/dependencies/dependencies-with-yield.md', 'advanced/advanced-dependencies.md']

C:\Users\hp\Desktop\hybrid_rag>python -m eval.eval_retrieval --metric all --save dense

=== HIT_RATE @ 5 ===
Overall (37 queries): 0.973
  - direct   (14 queries): 1.000
  - symbol   (14 queries): 0.929
  - multi    ( 9 queries): 1.000

Non-perfect cases (1):
  [s03] (symbol) hit_rate=0.00 | HTTP status code 422
      expected: ['tutorial/handling-errors.md', 'tutorial/query-params.md', 'advanced/additional-responses.md']
      got:      ['tutorial/response-status-code.md', 'tutorial/path-operation-configuration.md', 'reference/status.md']

=== RECALL @ 5 ===
Overall (37 queries): 0.892
  - direct   (14 queries): 1.000
  - symbol   (14 queries): 0.929
  - multi    ( 9 queries): 0.667

Non-perfect cases (7):
  [s03] (symbol) recall=0.00 | HTTP status code 422
      expected: ['tutorial/handling-errors.md', 'tutorial/query-params.md', 'advanced/additional-responses.md']
      got:      ['tutorial/response-status-code.md', 'tutorial/path-operation-configuration.md', 'reference/status.md']
  [m01] (multi) recall=0.50 | How do I use a dependency to get the current user from an OAuth2 bearer token?
      expected: ['tutorial/dependencies/index.md', 'tutorial/security/get-current-user.md']
      got:      ['tutorial/security/get-current-user.md', 'tutorial/security/simple-oauth2.md', 'advanced/security/oauth2-scopes.md', 'tutorial/security/oauth2-jwt.md']
  [m02] (multi) recall=0.50 | How do I override a database dependency with a test database in tests?
      expected: ['advanced/testing-dependencies.md', 'how-to/testing-database.md']
      got:      ['advanced/testing-dependencies.md', 'advanced/settings.md', 'tutorial/dependencies/sub-dependencies.md']
  [m03] (multi) recall=0.50 | How do I raise an HTTPException inside a dependency that uses yield?
      expected: ['tutorial/dependencies/dependencies-with-yield.md', 'tutorial/handling-errors.md']
      got:      ['tutorial/dependencies/dependencies-with-yield.md', 'advanced/advanced-dependencies.md']
  [m04] (multi) recall=0.50 | How do I accept form fields and an uploaded file in the same request?
      expected: ['tutorial/request-forms-and-files.md', 'tutorial/request-files.md']
      got:      ['tutorial/request-forms-and-files.md', 'tutorial/request-form-models.md', 'tutorial/request-forms.md']
  [m07] (multi) recall=0.50 | How do I set a custom status code and add a response header in a path operation?
      expected: ['advanced/response-change-status-code.md', 'advanced/response-headers.md']
      got:      ['tutorial/path-operation-configuration.md', 'advanced/response-change-status-code.md', 'tutorial/response-status-code.md', 'advanced/additional-status-codes.md']
  [m09] (multi) recall=0.50 | How do I add a dependency to a whole router or to every path operation in the app?
      expected: ['tutorial/dependencies/global-dependencies.md', 'tutorial/bigger-applications.md']
      got:      ['tutorial/bigger-applications.md', 'tutorial/frontend.md']
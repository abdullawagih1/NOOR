import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";
import { getPublicEnv } from "@/lib/env/public";
import { logServerError } from "@/lib/observability/log";

const PROTECTED_PREFIXES = ["/admin", "/clinician", "/reviewer", "/quality"];

function isProtectedPath(pathname: string): boolean {
  return PROTECTED_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)
  );
}

/**
 * Refreshes the Supabase session on every request and blocks unauthenticated
 * access to workspace routes at the edge. This is a coarse gate only —
 * membership status and permission checks happen server-side in each
 * workspace layout (requireActiveMembership / requirePermission), because
 * middleware cannot safely query the database per request at this layer
 * and must not be the sole authorization boundary.
 */
export async function updateSession(request: NextRequest) {
  let response = NextResponse.next({ request: { headers: request.headers } });

  let env;
  try {
    env = getPublicEnv();
  } catch (error) {
    // Fail closed on protected routes rather than silently letting traffic
    // through when the environment is misconfigured. Middleware must never
    // throw uncaught, so this is a try/catch rather than letting
    // getPublicEnv()'s validation error propagate — but the validation
    // failure is logged, since "every workspace route bounces to /login"
    // is otherwise indistinguishable from ordinary expired sessions.
    logServerError("middleware.public_env_invalid", error, { path: request.nextUrl.pathname });
    if (isProtectedPath(request.nextUrl.pathname)) {
      const loginUrl = request.nextUrl.clone();
      loginUrl.pathname = "/login";
      loginUrl.search = "";
      return NextResponse.redirect(loginUrl);
    }
    return response;
  }

  const supabase = createServerClient(env.NEXT_PUBLIC_SUPABASE_URL, env.NEXT_PUBLIC_SUPABASE_ANON_KEY, {
    cookies: {
      getAll() {
        return request.cookies.getAll();
      },
      setAll(cookiesToSet) {
        cookiesToSet.forEach(({ name, value }) => request.cookies.set(name, value));
        response = NextResponse.next({ request: { headers: request.headers } });
        cookiesToSet.forEach(({ name, value, options }) =>
          response.cookies.set(name, value, options)
        );
      },
    },
  });

  const {
    data: { user },
    error: userError,
  } = await supabase.auth.getUser();

  // A failed revalidation is still treated as "no user" (fail closed), but
  // an unreachable Auth service is not the same event as an expired
  // session and must not be recorded as one. "No session at all" is the
  // normal state of every anonymous request to a public route, so it is
  // excluded rather than logged on every visit.
  const sessionMissing =
    userError?.name === "AuthSessionMissingError" || userError?.code === "session_missing";
  if (userError && !sessionMissing) {
    logServerError("middleware.get_user_failed", userError, { path: request.nextUrl.pathname });
  }

  if (!user && isProtectedPath(request.nextUrl.pathname)) {
    const loginUrl = request.nextUrl.clone();
    loginUrl.pathname = "/login";
    loginUrl.search = "";
    loginUrl.searchParams.set("next", request.nextUrl.pathname);
    return NextResponse.redirect(loginUrl);
  }

  return response;
}

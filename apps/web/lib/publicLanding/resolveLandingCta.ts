import { getAuthenticatedContext, toPostLoginAccess } from "@/lib/auth/context";
import { resolvePostLoginDestination } from "@/lib/auth/redirect";
import type { PublicLandingCta } from "./PublicLandingCta";

/**
 * The public landing's primary call-to-action, resolved once per
 * request on the server (LX-1.2 mission §22/§24) — never computed or
 * switched on the client, so there is no flash between "Sign in" and
 * "Open NOOR".
 *
 * An unauthenticated visitor gets the pre-LX-1.2 default. An
 * authenticated visitor — regardless of whether their membership
 * resolves cleanly — gets "Open NOOR" pointed at whatever
 * `resolvePostLoginDestination` would send them to on a fresh sign-in
 * (their workspace, or /access-denied): the same destination reached
 * by clicking "Sign in" while already authenticated, so the two paths
 * never disagree.
 *
 * A membership resolution that actually failed is the one case that
 * falls back to the unauthenticated CTA: this is a PUBLIC page that
 * must still render, and /login re-resolves the destination (loudly,
 * via requireActiveMembership, once the caller is inside) instead of
 * this page guessing at /access-denied on the strength of an error.
 */
export async function resolveLandingCta(): Promise<PublicLandingCta> {
  const access = await getAuthenticatedContext();
  if (access.kind === "unauthenticated" || access.kind === "resolution_failed") {
    return { href: "/login", label: "Sign in" };
  }
  return {
    href: resolvePostLoginDestination(undefined, toPostLoginAccess(access)),
    label: "Open NOOR",
  };
}

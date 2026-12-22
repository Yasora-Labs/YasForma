package org.yasoralabs.yasforma;

/** Nav bar floats on top from this width (dp); narrower screens get a bottom bar. */
final class NavLayout {
    static final int BREAKPOINT_DP = 600;

    private NavLayout() {}

    static boolean atBottom(int widthDp) {
        return widthDp < BREAKPOINT_DP;
    }
}

# About the tabbar

There are `4` kinds of `tabbar`:

- 0 `No tabbar`: There is only one page entry and no `tabbar` at the bottom. Often used for temporary event pages.
- 1 `Native tabbar`: Uses `switchTab` to switch tabs, and `tabbar` pages are cached.
  - Advantages: The native tabbar renders first and is cached.
  - Disadvantages: You can only use 2 sets of images for the selected and unselected states. Changing colors means replacing the images (or using iconfont).
- 2 `Cached custom tabbar`: Uses `switchTab` to switch tabs, and `tabbar` pages are cached. Uses the `tabbar` component of a third-party UI library and hides the native `tabbar`.
  - Advantages: You can use any `svg icon` you want and change text colors easily. It is cached, and you can add all kinds of fancy animations.
  - Disadvantages: The tabbar flickers the first time it is clicked.
- 3 `Uncached custom tabbar`: Uses `navigateTo` to switch the `tabbar`, and `tabbar` pages are not cached. Uses the `tabbar` component of a third-party UI library.
  - Advantages: You can use any svg icon you want and change text colors easily. You can add all kinds of fancy animations.
  - Disadvantages: The `tabbar` flickers the first time it is clicked, and there is no caching.


> Note: You need to implement the fancy effects yourself. This template does not provide them.

# Maintainer: Personal PDF Suite Contributors
pkgname=personal-pdf-suite
pkgver=0.1.0
pkgrel=1
pkgdesc="Offline Linux PDF viewer and editor with vector text editing, annotation, and organization tools"
arch=('x86_64')
url="https://github.com/NaveenKumarYeluri/personal-pdf-linux"
license=('MIT')
depends=('python' 'pyside6' 'qt6-svg' 'python-pymupdf' 'python-pillow' 'python-numpy')
optdepends=('cups: native printer discovery and printing'
            'xdg-utils: open external web links')
source=()
sha256sums=()

package() {
  local _appdir="$pkgdir/usr/lib/$pkgname"

  install -d "$_appdir" \
    "$pkgdir/usr/bin" \
    "$pkgdir/usr/share/applications" \
    "$pkgdir/usr/share/metainfo" \
    "$pkgdir/usr/share/icons/hicolor/512x512/apps" \
    "$pkgdir/usr/share/icons/hicolor/scalable/apps"

  cp -a "$startdir/app" "$_appdir/app"
  cp -a "$startdir/assets" "$_appdir/assets"
  find "$_appdir" -type d -name '__pycache__' -prune -exec rm -rf {} +
  find "$_appdir" -type f -name '*.py[co]' -delete

  install -Dm755 "$startdir/packaging/launcher.sh" "$pkgdir/usr/bin/$pkgname"
  install -Dm644 "$startdir/assets/personal-pdf-suite.desktop" \
    "$pkgdir/usr/share/applications/$pkgname.desktop"
  install -Dm644 "$startdir/assets/personal-pdf-suite.metainfo.xml" \
    "$pkgdir/usr/share/metainfo/$pkgname.metainfo.xml"
  install -Dm644 "$startdir/assets/personal-pdf-suite.png" \
    "$pkgdir/usr/share/icons/hicolor/512x512/apps/$pkgname.png"
  install -Dm644 "$startdir/assets/personal-pdf-suite.svg" \
    "$pkgdir/usr/share/icons/hicolor/scalable/apps/$pkgname.svg"
}

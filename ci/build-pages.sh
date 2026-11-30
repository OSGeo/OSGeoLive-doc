# ------------------------------------------------------------------------------
# GitHub Actions scripts
# Copyright(c) pgRouting Contributors
#
# Main configuration
# ------------------------------------------------------------------------------

DIR=$(git rev-parse --show-toplevel)
pushd "${DIR}" > /dev/null || exit
pushd build > /dev/null || exit
cmake -DSPHINX_FLAGS='-j auto' ..
make
popd
bash scripts/clean-images.sh
touch build/_build/html/.nojekyll # needed for gh pages to keep dirs starting with _
du -h build/_build/html
popd

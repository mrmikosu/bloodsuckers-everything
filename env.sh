# Im Workspace-Stamm ausführen: source ./env.sh
export PATH="$PWD/.bse-dev/blood:$PWD/.bse-dev/zword:$PATH"
# Blood refuses a store inside the checkout. Keep one store per worktree.
_bse_id=$(printf '%s' "$PWD" | shasum -a 256 | awk '{print $1}')
export BLOOD_DB="${BLOOD_DB:-$HOME/.cache/bse/${_bse_id}/blood-db}"
case "$BLOOD_DB" in
  "$PWD"|"$PWD"/*) export BLOOD_DB="$HOME/.cache/bse/${_bse_id}/blood-db" ;;
esac
mkdir -p "$BLOOD_DB"
unset _bse_id

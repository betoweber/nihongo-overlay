#!/bin/sh
# Answers like `yomibento worker`, for trying the strip. FAKE is short, long,
# nothing, error, die, or leaving (gone once, with the request unanswered, like an idle worker); FAKE_WAIT is the seconds before the words and before the translation.
here=$(dirname "$0")
case_=${FAKE:-short}
wait_=${FAKE_WAIT:-0.3}
while IFS= read -r request; do
	id=${request#*\"id\":}
	id=${id%%,*}
	case $request in
	*'"op":"read"'*)
		if [ "$case_" = leaving ] && [ ! -e "${XDG_RUNTIME_DIR}/left" ]; then
			: >"$XDG_RUNTIME_DIR/left"
			exit 0
		fi
		image=${request#*\"image\":\"}
		rm -f "${image%%\"*}"
		case $case_ in
		die) exit 1 ;;
		error) printf '{"id":%s,"event":"error","message":"The text reading model could not be loaded."}\n' "$id"; continue ;;
		nothing) printf '{"id":%s,"event":"blocks","blocks":[]}\n{"id":%s,"event":"done"}\n' "$id" "$id"; continue ;;
		esac
		printf '{"id":%s,"event":"blocks","blocks":["勇者よ、この村を救ってくれないか。","はい　いいえ","所持金 1200G　　どうぐ　そうび　つよさ　さくせん"],"boxes":[[460,700,1000,110],[1300,480,170,40],[60,40,900,44]]}\n' "$id"
		;;
	esac
	line=$here/$case_.json
	[ -f "$line" ] || line=$here/short.json
	sleep "$wait_"
	printf '{"id":%s,"event":"line","line":%s}\n' "$id" "$(cat "$line")"
	sleep "$wait_"
	case $request in
	*'"translate":true'*) printf '{"id":%s,"event":"translation","text":"Hero, won'\''t you save this village?"}\n' "$id" ;;
	esac
	printf '{"id":%s,"event":"done"}\n' "$id"
done

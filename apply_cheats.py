#!/usr/bin/env python3
# Adds our extra cheats to the source just before the build, for both Zero Hour and base Generals.
# Stops if the source has changed.
done = set()

def edit(path, old, new):
    # shared Core files are patched once, even though both games are processed
    if path.startswith("Core/") and (path, old, new) in done:
        return
    text = open(path, encoding="utf-8").read()
    if text.count(old) != 1:
        raise SystemExit(f"Cannot patch {path}: expected one match for {old!r}")
    open(path, "w", encoding="utf-8").write(text.replace(old, new))
    done.add((path, old, new))

def run(GAME):
    MENU = GAME + "Source/GameClient/GUI/GUICallbacks/Menus/CheatMenu.cpp"
    PLAYER = GAME + "Include/Common/Player.h"
    BODY = GAME + "Source/GameLogic/Object/Body/ActiveBody.cpp"

    # The new cheat's number
    edit("Core/GameEngine/Include/GameLogic/GXSinglePlayerCheat.h", "\tCOUNT\n",
         "\tTOGGLE_GOD_MODE,\n\tTOGGLE_ONE_HIT,\n\tTOGGLE_NO_COOLDOWN,\n\tCOUNT\n")

    # Remember on/off for each player, off at the start of a game
    edit(PLAYER, "\tvoid toggleInstantBuild()",
         "\tBool m_gxGodMode = FALSE;\n\tBool m_gxOneHit = FALSE;\n\tBool m_gxNoCooldown = FALSE;\n\tvoid toggleInstantBuild()")
    edit(GAME + "Source/Common/RTS/Player.cpp", "\tm_DEMO_instantBuild = FALSE;\n",
         "\tm_DEMO_instantBuild = FALSE;\n\tm_gxGodMode = FALSE;\n\tm_gxOneHit = FALSE;\n\tm_gxNoCooldown = FALSE;\n")

    edit("Core/GameEngine/Source/GameLogic/System/GameLogicDispatch.cpp",
         "\t\t\t\tcase GXSinglePlayerCheat::REVEAL_MAP:\n",
         "\t\t\t\tcase GXSinglePlayerCheat::TOGGLE_GOD_MODE:\n"
         "\t\t\t\t\tmsgPlayer->m_gxGodMode = !msgPlayer->m_gxGodMode;\n"
         "\t\t\t\t\tbreak;\n"
         "\t\t\t\tcase GXSinglePlayerCheat::TOGGLE_ONE_HIT:\n"
         "\t\t\t\t\tmsgPlayer->m_gxOneHit = !msgPlayer->m_gxOneHit;\n"
         "\t\t\t\t\tbreak;\n"
         "\t\t\t\tcase GXSinglePlayerCheat::TOGGLE_NO_COOLDOWN:\n"
         "\t\t\t\t\tmsgPlayer->m_gxNoCooldown = !msgPlayer->m_gxNoCooldown;\n"
         "\t\t\t\t\tbreak;\n"
         "\t\t\t\tcase GXSinglePlayerCheat::REVEAL_MAP:\n")

    # Ignore damage to your own units and buildings (selling and scripted removal still work)
    edit(BODY, "\tif( obj->isEffectivelyDead() )\n\t\treturn;\n\n",
         "\tif( obj->isEffectivelyDead() )\n\t\treturn;\n\n"
         "\tPlayer *gxOwner = obj->getControllingPlayer();\n"
         "\tif( gxOwner && gxOwner->m_gxGodMode && damageInfo->in.m_damageType != DAMAGE_HEALING\n"
         "\t\t\t&& damageInfo->in.m_damageType != DAMAGE_UNRESISTABLE )\n\t\treturn;\n\n")

    # One-hit kill: any real hit from your side on an enemy takes all its health
    SANITY = "\t// sanity check the damage value -- can't apply negative damage\n"
    edit(BODY, SANITY,
         "\tObject *gxDamager = TheGameLogic->findObjectByID( damageInfo->in.m_sourceID );\n"
         "\tif( !alreadyHandled && amount > 0.0f && gxDamager && damageInfo->in.m_damageType != DAMAGE_UNRESISTABLE )\n"
         "\t{\n\t\tPlayer *gxAttacker = gxDamager->getControllingPlayer();\n"
         "\t\tif( gxAttacker && gxAttacker->m_gxOneHit && gxDamager->getRelationship( obj ) == ENEMIES )\n"
         "\t\t\tamount = m_maxHealth;\n\t}\n\n" + SANITY)

    # The buttons, showing ON or OFF
    edit(MENU, "\tBool instantBuildShown()",
         "\tInt s_gxToggles[GXSinglePlayerCheat::COUNT] = {};\n"
         "\tUnsignedInt s_gxFrame[GXSinglePlayerCheat::COUNT] = {};\n\n"
         "\tvoid setGxLabel(Int cheat)\n\t{\n"
         "\t\tPlayer *player = ThePlayerList ? ThePlayerList->getLocalPlayer() : nullptr;\n"
         "\t\tBool god = cheat == GXSinglePlayerCheat::TOGGLE_GOD_MODE;\n"
         "\t\tBool hit = cheat == GXSinglePlayerCheat::TOGGLE_ONE_HIT;\n"
         "\t\tBool on = player && (god ? player->m_gxGodMode : hit ? player->m_gxOneHit : player->m_gxNoCooldown);\n"
         "\t\tif (TheGameLogic && TheGameLogic->getFrame() == s_gxFrame[cheat] && (s_gxToggles[cheat] & 1))\n"
         "\t\t\ton = !on;\n"
         "\t\tif (s_buttons[cheat])\n"
         "\t\t\tGadgetButtonSetText(s_buttons[cheat], UnicodeString(god\n"
         '\t\t\t\t? (on ? L"God mode: ON" : L"God mode: OFF")\n'
         '\t\t\t\t: hit ? (on ? L"One-hit kill: ON" : L"One-hit kill: OFF")\n'
         '\t\t\t\t: (on ? L"No cooldowns: ON" : L"No cooldowns: OFF")));\n'
         "\t}\n\n\tBool instantBuildShown()")
    edit(MENU, "\t\tconst wchar_t *said = cheat ==",
         "\t\tif (cheat == GXSinglePlayerCheat::TOGGLE_GOD_MODE || cheat == GXSinglePlayerCheat::TOGGLE_ONE_HIT\n\t\t\t\t|| cheat == GXSinglePlayerCheat::TOGGLE_NO_COOLDOWN)\n\t\t{\n"
         "\t\t\tInt index = static_cast<Int>(cheat);\n"
         "\t\t\tif (TheGameLogic->getFrame() != s_gxFrame[index])\n\t\t\t{\n"
         "\t\t\t\ts_gxFrame[index] = TheGameLogic->getFrame();\n\t\t\t\ts_gxToggles[index] = 0;\n\t\t\t}\n"
         "\t\t\t++s_gxToggles[index];\n\t\t\tsetGxLabel(index);\n\t\t\treturn;\n\t\t}\n"
         "\t\tconst wchar_t *said = cheat ==")
    edit(MENU, "\tsetInstantLabel();\n\n\ts_hiddenOptions",
         "\tsetInstantLabel();\n\tsetGxLabel(GXSinglePlayerCheat::TOGGLE_GOD_MODE);\n"
         "\tsetGxLabel(GXSinglePlayerCheat::TOGGLE_ONE_HIT);\n"
         "\tsetGxLabel(GXSinglePlayerCheat::TOGGLE_NO_COOLDOWN);\n\n\ts_hiddenOptions")
    # Max veterancy: promotes only your selected units that can gain experience
    LOGIC = "Core/GameEngine/Source/GameLogic/System/GameLogicDispatch.cpp"
    edit("Core/GameEngine/Include/GameLogic/GXSinglePlayerCheat.h", "\tCOUNT\n",
         "\tMAX_VETERANCY,\n\tCOUNT\n")
    edit(LOGIC, "\t\t\t\tcase GXSinglePlayerCheat::REVEAL_MAP:\n",
         "\t\t\t\tcase GXSinglePlayerCheat::MAX_VETERANCY:\n"
         "\t\t\t\t\tif (currentlySelectedGroup)\n\t\t\t\t\t{\n"
         "\t\t\t\t\t\tconst VecObjectID &ids = currentlySelectedGroup->getAllIDs();\n"
         "\t\t\t\t\t\tfor (size_t i = 0; i < ids.size(); ++i)\n\t\t\t\t\t\t{\n"
         "\t\t\t\t\t\t\tObject *unit = TheGameLogic->findObjectByID(ids[i]);\n"
         "\t\t\t\t\t\t\tif (unit && unit->getControllingPlayer() == msgPlayer && unit->getExperienceTracker()\n"
         "\t\t\t\t\t\t\t\t\t&& unit->getExperienceTracker()->isTrainable())\n"
         "\t\t\t\t\t\t\t\tunit->getExperienceTracker()->setVeterancyLevel(LEVEL_HEROIC);\n"
         "\t\t\t\t\t\t}\n\t\t\t\t\t}\n\t\t\t\t\tbreak;\n"
         "\t\t\t\tcase GXSinglePlayerCheat::REVEAL_MAP:\n")
    text = open(LOGIC, encoding="utf-8").read()
    if '"GameLogic/ExperienceTracker.h"' not in text:
        edit(LOGIC, '#include "GameLogic/GXSinglePlayerCheat.h"\n',
             '#include "GameLogic/GXSinglePlayerCheat.h"\n#include "GameLogic/ExperienceTracker.h"\n')
    edit(MENU, "\t\tconst wchar_t *said = cheat ==",
         "\t\tif (cheat == GXSinglePlayerCheat::MAX_VETERANCY)\n\t\t\treturn;\n"
         "\t\tconst wchar_t *said = cheat ==")
    edit(MENU, "\n\n\ts_hiddenOptions",
         "\n\tif (s_buttons[GXSinglePlayerCheat::MAX_VETERANCY])\n"
         '\t\tGadgetButtonSetText(s_buttons[GXSinglePlayerCheat::MAX_VETERANCY], UnicodeString(L"Max veterancy (selected)"));\n'
         "\n\ts_hiddenOptions")
    # No cooldowns: superweapons, general's powers and special abilities are always ready
    SPM = GAME + "Source/GameLogic/Object/SpecialPower/SpecialPowerModule.cpp"
    edit(SPM, "\tconst Object* obj = getObject();\n\tconst SpecialPowerModuleData *modData = getSpecialPowerModuleData();\n\n\tif ( obj && modData )\n\t{\n\t\tPlayer *player = getObject()->getControllingPlayer();\n\t\tif ( player )\n\t\t{\n\t\t\tif ( modData->m_specialPowerTemplate->isSharedNSync())\n\t\t\t\treturn (",
         "\tconst Object* obj = getObject();\n\tconst SpecialPowerModuleData *modData = getSpecialPowerModuleData();\n\n"
         "\tif ( obj && obj->getControllingPlayer() && obj->getControllingPlayer()->m_gxNoCooldown )\n\t\treturn TRUE;\n\n"
         "\tif ( obj && modData )\n\t{\n\t\tPlayer *player = getObject()->getControllingPlayer();\n\t\tif ( player )\n\t\t{\n\t\t\tif ( modData->m_specialPowerTemplate->isSharedNSync())\n\t\t\t\treturn (")
    edit(SPM, "\tObject* obj = getObject();\n\tif (!obj)\n\t\treturn;\n\n\tPlayer* player = getObject()->getControllingPlayer();\n\tif (!player)\n\t\treturn;\n\n\t//Here, we make sure that general specials",
         "\tObject* obj = getObject();\n\tif (!obj)\n\t\treturn;\n\n\tPlayer* player = getObject()->getControllingPlayer();\n\tif (!player)\n\t\treturn;\n\n"
         "\tif (player->m_gxNoCooldown)\n\t{\n\t\tm_availableOnFrame = TheGameLogic->getFrame();\n\t\treturn;\n\t}\n\n"
         "\t//Here, we make sure that general specials")
    edit(SPM, "Real SpecialPowerModule::getPercentReady() const\n{\n",
         "Real SpecialPowerModule::getPercentReady() const\n{\n"
         "\tif ( getObject() && getObject()->getControllingPlayer() && getObject()->getControllingPlayer()->m_gxNoCooldown )\n\t\treturn 1.0f;\n\n")
    # Unit speed 1x-5x: your own units only; each tap goes up one step, then back to 1x
    edit("Core/GameEngine/Include/GameLogic/GXSinglePlayerCheat.h", "\tCOUNT\n", "\tCYCLE_SPEED,\n\tCOUNT\n")
    edit(PLAYER, "\tBool m_gxNoCooldown = FALSE;\n", "\tBool m_gxNoCooldown = FALSE;\n\tInt m_gxSpeed = 1;\n")
    edit(GAME + "Source/Common/RTS/Player.cpp", "\tm_gxNoCooldown = FALSE;\n", "\tm_gxNoCooldown = FALSE;\n\tm_gxSpeed = 1;\n")
    edit(LOGIC, "\t\t\t\tcase GXSinglePlayerCheat::REVEAL_MAP:\n",
         "\t\t\t\tcase GXSinglePlayerCheat::CYCLE_SPEED:\n"
         "\t\t\t\t\tmsgPlayer->m_gxSpeed = msgPlayer->m_gxSpeed % 5 + 1;\n"
         "\t\t\t\t\tbreak;\n"
         "\t\t\t\tcase GXSinglePlayerCheat::REVEAL_MAP:\n")

    LOCO = GAME + "Source/GameLogic/Object/Locomotor.cpp"
    edit(GAME + "Include/GameLogic/Locomotor.h", "\tReal\t\t\t\tm_brakingFactor;\n",
         "\tReal\t\t\t\tm_brakingFactor;\n\tReal\t\t\t\tm_gxMul = 1.0f;\n\tvoid gxApply(const Object *obj);\n")
    edit(LOCO, '#include "GameLogic/Locomotor.h"\n', '#include "GameLogic/Locomotor.h"\n#include "Common/Player.h"\n')
    edit(LOCO, "Real Locomotor::getMaxSpeedForCondition(BodyDamageType condition) const\n",
         "void Locomotor::gxApply(const Object *obj)\n{\n"
         "\tPlayer *owner = obj ? obj->getControllingPlayer() : nullptr;\n"
         "\tm_gxMul = (owner && owner->getPlayerType() == PLAYER_HUMAN && owner->m_gxSpeed > 1) ? (Real)owner->m_gxSpeed : 1.0f;\n}\n\n"
         "Real Locomotor::getMaxSpeedForCondition(BodyDamageType condition) const\n")
    edit(LOCO, "\t\tspeed = m_maxSpeed;\n\n\treturn speed;", "\t\tspeed = m_maxSpeed;\n\n\treturn speed * m_gxMul;")
    edit(LOCO, "\t\tturn *= TURN_FACTOR;\t// monster turning ability\n\n\treturn turn;",
         "\t\tturn *= TURN_FACTOR;\t// monster turning ability\n\n\treturn turn * m_gxMul;")
    edit(LOCO, "\treturn accel;", "\treturn accel * m_gxMul;")
    edit(LOCO, "\treturn braking;", "\treturn braking * m_gxMul;")
    edit(LOCO, "\treturn lift;", "\treturn lift * m_gxMul;")
    edit(LOCO, "void Locomotor::locoUpdate_moveTowardsAngle(Object* obj, Real goalAngle)\n{\n",
         "void Locomotor::locoUpdate_moveTowardsAngle(Object* obj, Real goalAngle)\n{\n\tgxApply(obj);\n")
    edit(LOCO, "Bool Locomotor::locoUpdate_maintainCurrentPosition(Object* obj)\n{\n",
         "Bool Locomotor::locoUpdate_maintainCurrentPosition(Object* obj)\n{\n\tgxApply(obj);\n")
    text = open(LOCO, encoding="utf-8").read()
    head, sep, rest = text.partition("void Locomotor::locoUpdate_moveTowardsPosition(")
    brace = rest.index("{\n") + 2
    open(LOCO, "w", encoding="utf-8").write(head + sep + rest[:brace] + "\tgxApply(obj);\n" + rest[brace:])

    edit(MENU, "\t}\n\n\tBool instantBuildShown()",
         "\t}\n\n\tvoid setSpeedLabel(Int pending)\n\t{\n"
         "\t\tPlayer *player = ThePlayerList ? ThePlayerList->getLocalPlayer() : nullptr;\n"
         "\t\tInt now = player ? player->m_gxSpeed : 1;\n"
         "\t\tInt shown = (now - 1 + pending) % 5 + 1;\n"
         "\t\tif (s_buttons[GXSinglePlayerCheat::CYCLE_SPEED])\n"
         "\t\t\tGadgetButtonSetText(s_buttons[GXSinglePlayerCheat::CYCLE_SPEED],\n"
         '\t\t\t\tUnicodeString(shown == 1 ? L"Unit speed: 1x" : shown == 2 ? L"Unit speed: 2x" : shown == 3 ? L"Unit speed: 3x"\n'
         '\t\t\t\t\t: shown == 4 ? L"Unit speed: 4x" : L"Unit speed: 5x"));\n'
         "\t}\n\n\tBool instantBuildShown()")
    edit(MENU, "\t\tif (cheat == GXSinglePlayerCheat::MAX_VETERANCY)\n\t\t\treturn;\n",
         "\t\tif (cheat == GXSinglePlayerCheat::CYCLE_SPEED)\n\t\t{\n"
         "\t\t\tInt index = static_cast<Int>(cheat);\n"
         "\t\t\tif (TheGameLogic->getFrame() != s_gxFrame[index])\n\t\t\t{\n"
         "\t\t\t\ts_gxFrame[index] = TheGameLogic->getFrame();\n\t\t\t\ts_gxToggles[index] = 0;\n\t\t\t}\n"
         "\t\t\t++s_gxToggles[index];\n\t\t\tsetSpeedLabel(s_gxToggles[index]);\n\t\t\treturn;\n\t\t}\n"
         "\t\tif (cheat == GXSinglePlayerCheat::MAX_VETERANCY)\n\t\t\treturn;\n")
    edit(MENU, "\tif (s_buttons[GXSinglePlayerCheat::MAX_VETERANCY])\n",
         "\tsetSpeedLabel(0);\n\tif (s_buttons[GXSinglePlayerCheat::MAX_VETERANCY])\n")
    # Two-column panel: cheats split over two columns, Close across the bottom
    edit(MENU, "\tconst Int colW = width * 300 / 800;\n\tconst Int rows = 1 + kButtons;\n\tconst Int panelH = margin * 2 + rows * rowH + (rows - 1) * gap + gap;\n\tconst Int x0 = (width - colW) / 2, y0 = (height - panelH) / 2;\n\ts_panel.lo.x = x0 - margin; s_panel.lo.y = y0;\n\ts_panel.hi.x = x0 + colW + margin; s_panel.hi.y = y0 + panelH;\n",
         "\tconst Int colW = width * 250 / 800, colGap = gap * 2;\n"
         "\tconst Int fullW = colW * 2 + colGap;\n"
         "\tconst Int perCol = (GXSinglePlayerCheat::COUNT + 1) / 2;\n"
         "\tconst Int rows = 1 + perCol + 1;\n"
         "\tconst Int panelH = margin * 2 + rows * rowH + (rows - 1) * gap + gap;\n"
         "\tconst Int x0 = (width - fullW) / 2, y0 = (height - panelH) / 2;\n"
         "\ts_panel.lo.x = x0 - margin; s_panel.lo.y = y0;\n"
         "\ts_panel.hi.x = x0 + fullW + margin; s_panel.hi.y = y0 + panelH;\n")
    edit(MENU, "x0, y, colW, rowH,\n\t\t\t&titleInst", "x0, y, fullW, rowH,\n\t\t\t&titleInst")
    edit(MENU, "\ty += rowH + gap;\n\tfor (Int i = 0; i < kButtons; ++i)\n\t{\n\t\tif (i == GXSinglePlayerCheat::COUNT)\n\t\t\ty += gap;\n",
         "\ty += rowH + gap;\n\tconst Int yTop = y;\n\tfor (Int i = 0; i < kButtons; ++i)\n\t{\n"
         "\t\tInt bx = x0 + (i < perCol ? 0 : colW + colGap);\n"
         "\t\tInt by = yTop + (i < perCol ? i : i - perCol) * (rowH + gap);\n"
         "\t\tInt bw = colW;\n"
         "\t\tif (i == GXSinglePlayerCheat::COUNT)\n\t\t{\n"
         "\t\t\tbx = x0;\n\t\t\tby = yTop + perCol * (rowH + gap) + gap;\n\t\t\tbw = fullW;\n\t\t}\n")
    edit(MENU, "WIN_STATUS_ENABLED, x0, y, colW, rowH,\n\t\t\t&buttonInst", "WIN_STATUS_ENABLED, bx, by, bw, rowH,\n\t\t\t&buttonInst")
    edit(MENU, "\t\ts_buttons[i] = button;\n\t\ty += rowH + gap;\n", "\t\ts_buttons[i] = button;\n")


    # Campaign missions count as single player: the "how many humans" test must not hide the menu there
    edit("Core/GameEngine/Include/GameLogic/GXSinglePlayerCheat.h",
         "return TheGameLogic && !TheGameLogic->isInMultiplayerGame() && humanPlayers() <= 1;",
         "return TheGameLogic && !TheGameLogic->isInMultiplayerGame()\n"
         "\t\t&& (TheGameLogic->getGameMode() == GAME_SINGLE_PLAYER || humanPlayers() <= 1);")

run("GeneralsMD/Code/GameEngine/")
run("Generals/Code/GameEngine/")
print("Cheats applied")

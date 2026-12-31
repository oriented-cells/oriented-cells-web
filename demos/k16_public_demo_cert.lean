prelude
import Init.Data.Int.Basic
import Init.Data.List.Basic

-- Auto-generated standalone prelude+Init K-16 CycleLedger-Cert v1.1.0 Proof-Certificate Sidecar
-- Pure Lean 4 Init kernel (zero external imports, zero custom axioms, zero floats)
-- Certifies: (1) exact ledger balance conservation (sum bal == 0) with strict node bounds (u,v < nNodes),
--            (2) every certified wash cycle is a simple (Nodup) cycle with exact zero net balance,
--            (3) sum of certified wash cycles <= observed gross edge capacities (residual >= 0),
--            (4) subtracting certified wash cycles preserves every account net balance identically,
--            (5) causal temporal cycles (k >= 2) are simple (Nodup vertices & timed steps) closed directed
--                chains u_0->...->u_0 with monotone timestamps within maxWin, directly bound to raw
--                timedTxs without double-counting (used <= orig <= gross), allEdgesPos gross, and
--                expCausalWash <= expWash,
--            (6) in MULTI_WINDOW bundles, exact cross-slice gross ledger equality (slice_i.gross == slice_0.gross).

namespace K16Cert

def natRangeAux : Nat → List Nat → List Nat
  | 0, acc => acc
  | n + 1, acc => natRangeAux n (n :: acc)

def natRange (n : Nat) : List Nat := natRangeAux n []

def memNat (x : Nat) : List Nat → Bool
  | [] => false
  | y :: rest => (x == y) || memNat x rest

def nodupNat : List Nat → Bool
  | [] => true
  | x :: rest => (!memNat x rest) && nodupNat rest

def memTimedEdge (e : Nat × Nat × Int) : List (Nat × Nat × Int) → Bool
  | [] => false
  | x :: rest =>
      ((e.1 == x.1) && (e.2.1 == x.2.1) && (e.2.2 == x.2.2)) || memTimedEdge e rest

def nodupTimedEdges : List (Nat × Nat × Int) → Bool
  | [] => true
  | e :: rest => (!memTimedEdge e rest) && nodupTimedEdges rest

def causalCycleNodes : List (Nat × Nat × Int) → List Nat
  | [] => []
  | (u, _, _) :: rest => u :: causalCycleNodes rest

def sumAmountsAcc (acc : Int) : List (Nat × Nat × Int) → Int
  | [] => acc
  | (_, _, a) :: rest => sumAmountsAcc (acc + a) rest

def sumAmounts (edges : List (Nat × Nat × Int)) : Int := sumAmountsAcc 0 edges

def allEdgesPos (nNodes : Nat) : List (Nat × Nat × Int) → Bool
  | [] => true
  | (u, v, a) :: rest =>
      decide (u < nNodes) && decide (v < nNodes) && decide (a > 0) && allEdgesPos nNodes rest

def edgeFlowAcc (u v : Nat) (acc : Int) : List (Nat × Nat × Int) → Int
  | [] => acc
  | (a, b, w) :: rest =>
      if a == u && b == v then edgeFlowAcc u v (acc + w) rest
      else edgeFlowAcc u v acc rest

def edgeFlow (u v : Nat) (edges : List (Nat × Nat × Int)) : Int := edgeFlowAcc u v 0 edges

def nodeBalAcc (v : Nat) (acc : Int) : List (Nat × Nat × Int) → Int
  | [] => acc
  | (a, b, w) :: rest =>
      if a == b then nodeBalAcc v acc rest
      else if b == v then nodeBalAcc v (acc + w) rest
      else if a == v then nodeBalAcc v (acc - w) rest
      else nodeBalAcc v acc rest

def nodeBal (v : Nat) (edges : List (Nat × Nat × Int)) : Int := nodeBalAcc v 0 edges

def sumBalancesAcc (edges : List (Nat × Nat × Int)) (acc : Int) : List Nat → Int
  | [] => acc
  | v :: rest => sumBalancesAcc edges (acc + nodeBal v edges) rest

def checkGrossConservation (nNodes : Nat) (gross : List (Nat × Nat × Int)) (expGross : Int) : Bool :=
  allEdgesPos nNodes gross &&
  (sumAmounts gross == expGross) &&
  (sumBalancesAcc gross 0 (natRange nNodes) == 0)

def cycleEdgesAux (first : Nat) (amt : Int) : List Nat → List (Nat × Nat × Int)
  | [] => []
  | [last] => [(last, first, amt)]
  | u :: v :: rest => (u, v, amt) :: cycleEdgesAux first amt (v :: rest)

def cycleEdges (nodes : List Nat) (amt : Int) : List (Nat × Nat × Int) :=
  match nodes with
  | [] => []
  | first :: _ => cycleEdgesAux first amt nodes

def flattenCycles : List (List Nat × Int) → List (Nat × Nat × Int)
  | [] => []
  | (nodes, amt) :: rest => cycleEdges nodes amt ++ flattenCycles rest

def checkAllNodesZeroNet (edges : List (Nat × Nat × Int)) : List Nat → Bool
  | [] => true
  | v :: rest => (nodeBal v edges == 0) && checkAllNodesZeroNet edges rest

def checkAllNodeIdsBound (nNodes : Nat) : List Nat → Bool
  | [] => true
  | v :: rest => decide (v < nNodes) && checkAllNodeIdsBound nNodes rest

def checkCyclesValid (nNodes : Nat) : List (List Nat × Int) → Bool
  | [] => true
  | (nodes, amt) :: rest =>
      decide (amt > 0) &&
      decide (nodes.length > 0) &&
      checkAllNodeIdsBound nNodes nodes &&
      nodupNat nodes &&
      checkAllNodesZeroNet (cycleEdges nodes amt) nodes &&
      checkCyclesValid nNodes rest

def checkWithinCap (gross wash : List (Nat × Nat × Int)) : List (Nat × Nat × Int) → Bool
  | [] => true
  | (u, v, _) :: rest =>
      decide (edgeFlow u v wash <= edgeFlow u v gross) &&
      checkWithinCap gross wash rest

def checkWashDecompAux (nNodes : Nat) (nodeList : List Nat) (gross wash : List (Nat × Nat × Int))
    (cycles : List (List Nat × Int)) (expWash : Int) : Bool :=
  allEdgesPos nNodes gross &&
  checkCyclesValid nNodes cycles &&
  checkWithinCap gross wash wash &&
  checkAllNodesZeroNet wash nodeList &&
  (sumAmounts wash == expWash)

def checkWashDecomposition (nNodes : Nat) (gross : List (Nat × Nat × Int))
    (cycles : List (List Nat × Int)) (expWash : Int) : Bool :=
  checkWashDecompAux nNodes (natRange nNodes) gross (flattenCycles cycles) cycles expWash

def allTimedPos (nNodes : Nat) : List (Nat × Nat × Int × Int) → Bool
  | [] => true
  | (u, v, _, a) :: rest =>
      decide (u < nNodes) && decide (v < nNodes) && decide (a > 0) && allTimedPos nNodes rest

def sumTimedAmountsAcc (acc : Int) : List (Nat × Nat × Int × Int) → Int
  | [] => acc
  | (_, _, _, a) :: rest => sumTimedAmountsAcc (acc + a) rest

def sumTimedAmounts (txs : List (Nat × Nat × Int × Int)) : Int := sumTimedAmountsAcc 0 txs

def timedFlowAcc (u v : Nat) (t : Int) (acc : Int) : List (Nat × Nat × Int × Int) → Int
  | [] => acc
  | (a, b, ts, w) :: rest =>
      if a == u && b == v && ts == t then timedFlowAcc u v t (acc + w) rest
      else timedFlowAcc u v t acc rest

def timedFlow (u v : Nat) (t : Int) (txs : List (Nat × Nat × Int × Int)) : Int :=
  timedFlowAcc u v t 0 txs

def timedPairFlowAcc (u v : Nat) (acc : Int) : List (Nat × Nat × Int × Int) → Int
  | [] => acc
  | (a, b, _, w) :: rest =>
      if a == u && b == v then timedPairFlowAcc u v (acc + w) rest
      else timedPairFlowAcc u v acc rest

def timedPairFlow (u v : Nat) (txs : List (Nat × Nat × Int × Int)) : Int :=
  timedPairFlowAcc u v 0 txs

def checkTimedWithinGross (gross : List (Nat × Nat × Int))
    (timedTxs : List (Nat × Nat × Int × Int)) : List (Nat × Nat × Int × Int) → Bool
  | [] => true
  | (u, v, _, _) :: rest =>
      decide (timedPairFlow u v timedTxs <= edgeFlow u v gross) &&
      checkTimedWithinGross gross timedTxs rest

def checkCausalEdgeChainAux (nNodes startNode : Nat) (t0 maxWin : Int)
    (prevDst : Nat) (prevTs : Int) : List (Nat × Nat × Int) → Bool
  | [] => (prevDst == startNode) && decide (prevTs - t0 <= maxWin)
  | (u, v, t) :: rest =>
      decide (u < nNodes) &&
      decide (v < nNodes) &&
      (u != v) &&
      (u == prevDst) &&
      decide (prevTs <= t) &&
      checkCausalEdgeChainAux nNodes startNode t0 maxWin v t rest

def checkCausalCycle (nNodes : Nat) (maxWin : Int) (edges : List (Nat × Nat × Int)) (amt : Int) : Bool :=
  match edges with
  | (u0, v0, t0) :: (u1, v1, t1) :: rest =>
      decide (amt > 0) &&
      decide (u0 < nNodes) &&
      decide (v0 < nNodes) &&
      (u0 != v0) &&
      nodupNat (causalCycleNodes edges) &&
      nodupTimedEdges edges &&
      checkCausalEdgeChainAux nNodes u0 t0 maxWin v0 t0 ((u1, v1, t1) :: rest)
  | _ => false

def checkCausalCyclesValid (nNodes : Nat) (maxWin : Int) : List (List (Nat × Nat × Int) × Int) → Bool
  | [] => true
  | (edges, amt) :: rest =>
      checkCausalCycle nNodes maxWin edges amt &&
      checkCausalCyclesValid nNodes maxWin rest

def attachAmt (amt : Int) : List (Nat × Nat × Int) → List (Nat × Nat × Int × Int)
  | [] => []
  | (u, v, t) :: rest => (u, v, t, amt) :: attachAmt amt rest

def flattenCausalTimed : List (List (Nat × Nat × Int) × Int) → List (Nat × Nat × Int × Int)
  | [] => []
  | (edges, amt) :: rest => attachAmt amt edges ++ flattenCausalTimed rest

def checkTimedWithinCap (orig used : List (Nat × Nat × Int × Int)) : List (Nat × Nat × Int × Int) → Bool
  | [] => true
  | (u, v, t, _) :: rest =>
      decide (timedFlow u v t used <= timedFlow u v t orig) &&
      checkTimedWithinCap orig used rest

def checkCausalTimedDecompAux (nNodes : Nat) (maxWin : Int)
    (gross : List (Nat × Nat × Int))
    (timedTxs usedTimed : List (Nat × Nat × Int × Int))
    (cycles : List (List (Nat × Nat × Int) × Int)) (expCausalWash expWash : Int) : Bool :=
  allEdgesPos nNodes gross &&
  allTimedPos nNodes timedTxs &&
  checkTimedWithinGross gross timedTxs timedTxs &&
  checkCausalCyclesValid nNodes maxWin cycles &&
  checkTimedWithinCap timedTxs usedTimed usedTimed &&
  (sumTimedAmounts usedTimed == expCausalWash) &&
  decide (expCausalWash <= expWash)

def checkCausalTimedDecomp (nNodes : Nat) (maxWin : Int)
    (gross : List (Nat × Nat × Int))
    (timedTxs : List (Nat × Nat × Int × Int))
    (cycles : List (List (Nat × Nat × Int) × Int)) (expCausalWash expWash : Int) : Bool :=
  checkCausalTimedDecompAux nNodes maxWin gross timedTxs (flattenCausalTimed cycles) cycles expCausalWash expWash

def grossEdgesEq : List (Nat × Nat × Int) → List (Nat × Nat × Int) → Bool
  | [], [] => true
  | (u1, v1, a1) :: r1, (u2, v2, a2) :: r2 =>
      (u1 == u2) && (v1 == v2) && (a1 == a2) && grossEdgesEq r1 r2
  | _, _ => false

def checkMultiWindowSliceEq (n0 : Nat) (g0 : List (Nat × Nat × Int)) (eg0 : Int)
    (ni : Nat) (gi : List (Nat × Nat × Int)) (egi : Int) : Bool :=
  (ni == n0) && (egi == eg0) && grossEdgesEq g0 gi

def nNodes_k16_public_demo : Nat := 9
def grossEdges_k16_public_demo : List (Nat × Nat × Int) := [(0, 2, 3000000000000000000), (0, 4, 10000000000000000003), (1, 1, 2000000000000000777), (3, 0, 12000000000000000009), (4, 5, 4000000000000000001), (5, 0, 1000000000000000000), (6, 7, 8000000000000000166), (7, 6, 3000000000000000055), (7, 8, 5000000000000000111), (8, 6, 5000000000000000111)]
def washCycles_k16_public_demo : List (List Nat × Int) := [([6, 7, 8], 5000000000000000111), ([6, 7], 3000000000000000055), ([0, 4, 5], 1000000000000000000), ([1], 2000000000000000777)]
def expGross_k16_public_demo : Int := 53000000000000001233
def expWash_k16_public_demo : Int := 26000000000000001220

theorem cert_conservation_k16_public_demo :
    checkGrossConservation nNodes_k16_public_demo grossEdges_k16_public_demo expGross_k16_public_demo = true :=
  Eq.refl true

theorem cert_wash_decomp_k16_public_demo :
    checkWashDecomposition nNodes_k16_public_demo grossEdges_k16_public_demo washCycles_k16_public_demo expWash_k16_public_demo = true :=
  Eq.refl true

def maxWin_k16_public_demo : Int := 600
def timedTxs_k16_public_demo : List (Nat × Nat × Int × Int) := [(0, 2, 1700, 3000000000000000000), (0, 4, 1450, 10000000000000000003), (1, 1, 1000, 2000000000000000777), (3, 0, 1400, 12000000000000000009), (4, 5, 1500, 4000000000000000001), (5, 0, 1600, 1000000000000000000), (6, 7, 1060, 5000000000000000111), (6, 7, 1300, 3000000000000000055), (7, 6, 1360, 3000000000000000055), (7, 8, 1120, 5000000000000000111), (8, 6, 1180, 5000000000000000111)]
def causalCycles_k16_public_demo : List (List (Nat × Nat × Int) × Int) := [([(6, 7, 1060), (7, 8, 1120), (8, 6, 1180)], 5000000000000000111), ([(6, 7, 1300), (7, 6, 1360)], 3000000000000000055), ([(0, 4, 1450), (4, 5, 1500), (5, 0, 1600)], 1000000000000000000)]
def expCausalWash_k16_public_demo : Int := 24000000000000000443

theorem cert_causal_window_k16_public_demo :
    checkCausalTimedDecomp nNodes_k16_public_demo maxWin_k16_public_demo grossEdges_k16_public_demo timedTxs_k16_public_demo causalCycles_k16_public_demo expCausalWash_k16_public_demo expWash_k16_public_demo = true :=
  Eq.refl true

end K16Cert

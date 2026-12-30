.data
v_x: .word 0
v_i: .word 0
.text
.globl main
main:
    li $t0, 2
    sw $t0, v_x
    li $t1, 3
    li $t2, 5
    ble $t1, $t2, L_else1
    li $t3, 100
    sw $t3, v_x
    lw $t4, v_x
    move $a0, $t4
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    j L_end2
L_else1:
L_end2:
L_while3:
    li $t5, 1
    li $t6, 2
    bne $t5, $t6, L_endwhile4
    li $t7, 0
    move $a0, $t7
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    j L_while3
L_endwhile4:
    li $t8, 2
    li $t9, 2
    add $t0, $t8, $t9
    li $t1, 4
    bne $t0, $t1, L_else5
    lw $t2, v_x
    move $a0, $t2
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    j L_end6
L_else5:
    li $t3, 99
    move $a0, $t3
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
L_end6:
    li $t4, 7
    sw $t4, v_i
L_for7:
    li $t5, 1
    li $t6, 0
    bge $t5, $t6, L_endfor8
    lw $t7, v_i
    move $a0, $t7
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    lw $t8, v_i
    li $t9, 1
    add $t0, $t8, $t9
    sw $t0, v_i
    j L_for7
L_endfor8:
    lw $t1, v_i
    move $a0, $t1
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $v0, 10
    syscall

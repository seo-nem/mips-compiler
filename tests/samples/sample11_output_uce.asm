.data
v_x: .word 0
v_i: .word 0
.text
.globl main
main:
    li $t0, 2
    sw $t0, v_x
    lw $t1, v_x
    move $a0, $t1
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $t2, 7
    sw $t2, v_i
    lw $t3, v_i
    move $a0, $t3
    li $v0, 1
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $v0, 10
    syscall
